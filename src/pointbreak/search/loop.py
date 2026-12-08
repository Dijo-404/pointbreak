import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .. import build, families
from ..config import Config
from ..harness.types import Evaluator
from . import DIALS, X_COLS, acquire, fit

HOLDOUT_INDEX = 1000
LEGACY_FAMILY = "pipenet"  # calls.parquet written before the family column existed
COLUMNS = [
    "model",
    "family",
    "phase",
    "round",
    "index",
    *X_COLS,
    *DIALS,
    "task_id",
    "correct",
    "parse_fail",
    "jaccard",
    "parsed",
    "cached",
]


def run_search(
    cfg: Config, alias: str, run: str, evaluate: Evaluator, root: Path = Path("runs")
) -> Path:
    family = families.load_family(cfg)
    path = root / run / alias / "calls.parquet"
    frame = read_calls(path, cfg.family) if path.exists() else pd.DataFrame(columns=COLUMNS)
    search = cfg.search

    if not _has(frame, cfg.family, "sobol", 0):
        xs = acquire.initial_points(search.round0_points, cfg.global_seed)
        indices = range(search.round0_points)
        frame = _extend(frame, _score(family, cfg, alias, evaluate, "sobol", 0, xs, indices), path)

    for rnd in range(1, search.rounds + 1):
        if not _has(frame, cfg.family, "adaptive", rnd):
            frame = _extend(frame, _adaptive_round(family, cfg, alias, evaluate, frame, rnd), path)
        if not _has(frame, cfg.family, "adaptive", rnd + 1) and _stop_reached(frame, cfg, rnd):
            break

    if not _has(frame, cfg.family, "holdout", 0):
        xs = acquire.holdout_points(search.holdout_points, cfg.global_seed + HOLDOUT_INDEX)
        indices = range(HOLDOUT_INDEX, HOLDOUT_INDEX + search.holdout_points)
        frame = _extend(
            frame, _score(family, cfg, alias, evaluate, "holdout", 0, xs, indices), path
        )

    return path


def read_calls(path: Path, family: str) -> pd.DataFrame:
    frame = pd.read_parquet(path)
    if "family" not in frame:
        frame["family"] = LEGACY_FAMILY
    frame["family"] = frame["family"].fillna(LEGACY_FAMILY)
    other = sorted(set(frame["family"]) - {family})
    if other:
        raise ValueError(f"{path} holds {other} calls, config family is {family!r}")
    return frame


def _has(frame: pd.DataFrame, family: str, phase: str, rnd: int) -> bool:
    mine = (frame["family"] == family) & (frame["phase"] == phase) & (frame["round"] == rnd)
    return bool(mine.any())


def _fit_rows(frame: pd.DataFrame, rnd: int) -> pd.DataFrame:
    adaptive = (frame["phase"] == "adaptive") & (frame["round"] <= rnd)
    return frame[(frame["phase"] == "sobol") | adaptive]


def _adaptive_round(
    family, cfg: Config, alias: str, evaluate: Evaluator, frame: pd.DataFrame, rnd: int
) -> pd.DataFrame:
    fitted = _fit_rows(frame, rnd - 1)
    boots = fit.bootstrap_fits(
        fitted[X_COLS].to_numpy(float),
        fitted["correct"].to_numpy(float),
        cfg.search.acquisition_bootstrap,
        cfg.global_seed + rnd,
    )
    xs = acquire.next_batch(
        np.stack([f.coef for f in boots]),
        cfg.search.points_per_round,
        cfg.search.min_dist,
        seed=cfg.global_seed + rnd,
        candidates=cfg.search.candidates,
        lam=cfg.search.lambda_,
    )
    start = cfg.search.round0_points + cfg.search.points_per_round * (rnd - 1)
    indices = range(start, start + len(xs))
    return _score(family, cfg, alias, evaluate, "adaptive", rnd, xs, indices)


def _stop_reached(frame: pd.DataFrame, cfg: Config, rnd: int) -> bool:
    fitted = _fit_rows(frame, rnd)
    boots = fit.bootstrap_fits(
        fitted[X_COLS].to_numpy(float),
        fitted["correct"].to_numpy(float),
        cfg.search.bootstrap,
        cfg.global_seed + rnd,
    )
    crossing = cfg.params["crossing_rate"]
    u = (cfg.search.stop_crossing - crossing.low) / (crossing.high - crossing.low)
    for degradation in (0.0, 1.0):
        interval = fit.pointbreak_ci(boots, 0, {1: u, 2: degradation})
        if interval is None or interval[1] - interval[0] >= cfg.search.stop_ci_width:
            return False
    return True


RETRY_STRIDE = 10_000
RETRIES = 5


def _build(family, cfg: Config, x, index: int):
    for k in range(RETRIES + 1):
        used = index + RETRY_STRIDE * k
        try:
            return used, build.build_task(family, tuple(float(v) for v in x), used, cfg.global_seed)
        except RuntimeError:
            continue
    raise RuntimeError(f"no scene for x={tuple(float(v) for v in x)} after {RETRIES + 1} seeds")


def _score(
    family, cfg: Config, alias: str, evaluate: Evaluator, phase: str, rnd: int, xs, indices
) -> pd.DataFrame:
    built = [_build(family, cfg, x, index) for x, index in zip(xs, indices, strict=True)]
    tasks = [task for _, task in built]
    results = {r.task_id: r for r in evaluate(tasks)}
    rows = []
    for x, (index, task) in zip(xs, built, strict=True):
        res = results[task.task_id]
        rows.append(
            {
                "model": alias,
                "family": cfg.family,
                "phase": phase,
                "round": rnd,
                "index": index,
                **dict(zip(X_COLS, (float(v) for v in x), strict=True)),
                **{name: task.params[name] for name in DIALS},
                "task_id": task.task_id,
                "correct": res.correct,
                "parse_fail": res.parse_fail,
                "jaccard": res.jaccard,
                "parsed": None if res.parsed is None else json.dumps(res.parsed),
                "cached": res.cached,
            }
        )
    return pd.DataFrame(rows, columns=COLUMNS)


def _extend(frame: pd.DataFrame, new: pd.DataFrame, path: Path) -> pd.DataFrame:
    frame = new if frame.empty else pd.concat([frame, new], ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".parquet.tmp")
    frame.to_parquet(tmp, index=False)
    os.replace(tmp, path)
    return frame
