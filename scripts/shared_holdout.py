import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from pointbreak import stats
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.harness.evaluate import make_evaluator
from pointbreak.harness.types import Mode
from pointbreak.search import X_COLS, acquire, loop
from pointbreak.search.fit import predict

ROOT = Path(__file__).resolve().parent.parent
N_POINTS = 100
SEED_OFFSET = 2000
INDEX = 50_000
BINS = 5
EPS = 1e-6
MAIN = ("haiku", "luna")


def fit_path(alias: str) -> Path:
    run = "main" if alias in MAIN else "extra"
    return ROOT / "runs" / run / alias / "fits.json"


def config_path(alias: str) -> Path:
    return ROOT / ("config.yaml" if alias in MAIN else "config.extra.yaml")


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def score(coef: list[float], frame: pd.DataFrame) -> dict:
    p = predict(np.array(coef), frame[X_COLS].to_numpy(dtype=float))
    y = frame["correct"].to_numpy(dtype=float)
    return {
        "brier": stats.brier(p.tolist(), y.astype(int).tolist()),
        "log_loss": log_loss(p, y),
        "mean_p": float(p.mean()),
        "reliability": stats.reliability_bins(p.tolist(), y.astype(int).tolist(), bins=BINS),
    }


def summarize(alias: str, frame: pd.DataFrame) -> dict:
    k, n = int(frame["correct"].sum()), len(frame)
    acc = k / n
    entry = {
        "n": n,
        "correct": k,
        "accuracy": acc,
        "wilson": list(stats.wilson(k, n)),
        "parse_fail": int(frame["parse_fail"].sum()),
        "brier_constant": acc * (1 - acc),
        "own_fit": {"source": str(fit_path(alias).relative_to(ROOT))}
        | score(json.loads(fit_path(alias).read_text())["coef"], frame),
    }
    rerun = ROOT / "reports" / "truncation_rerun.json"
    if alias in MAIN and rerun.exists():
        coef = json.loads(rerun.read_text())[alias]["refit_with_reruns"]["coef"]
        entry["fit_with_truncation_reruns"] = score(coef, frame)
    return entry


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("aliases", nargs="+")
    parser.add_argument("--points", type=int, default=N_POINTS)
    args = parser.parse_args()
    mode = Mode(os.environ.get("POINTBREAK_MODE", "replay"))
    models = {}
    for alias in args.aliases:
        cfg = load_config(config_path(alias))
        family = load_family(cfg)
        xs = acquire.initial_points(args.points, cfg.global_seed + SEED_OFFSET)
        path = ROOT / "runs" / "shared_holdout" / alias / "calls.parquet"
        evaluate = make_evaluator(cfg, alias, mode)
        frame = loop._score(
            family, cfg, alias, evaluate, "shared", 0, xs, range(INDEX, INDEX + args.points)
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        frame.to_parquet(path, index=False)
        if not fit_path(alias).exists():
            print(alias, "evaluated, no fit yet")
            continue
        models[alias] = summarize(alias, frame) | {"max_tokens": cfg.settings.max_tokens}
        m = models[alias]
        print(alias, m["n"], round(m["accuracy"], 3), round(m["own_fit"]["brier"], 3))
    out = ROOT / "reports" / "shared_holdout.json"
    old = json.loads(out.read_text())["models"] if out.exists() else {}
    report = {
        "n_points": args.points,
        "design": "scrambled Sobol",
        "seed": cfg.global_seed + SEED_OFFSET,
        "task_index_base": INDEX,
        "models": old | models,
    }
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
