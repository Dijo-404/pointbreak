import json
import sys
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
N_POINTS = 40
SEED_OFFSET = 2000
INDEX = 50_000
BINS = 5
EPS = 1e-6
MAIN = ("haiku", "luna")


def fit_path(alias: str) -> Path:
    run = "main" if alias in MAIN else "extra"
    return ROOT / "runs" / run / alias / "fits.json"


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
    cfg = load_config(ROOT / "config.extra.yaml")
    family = load_family(cfg)
    xs = acquire.initial_points(N_POINTS, cfg.global_seed + SEED_OFFSET)
    models = {}
    for alias in sys.argv[1:]:
        path = ROOT / "runs" / "shared_holdout" / alias / "calls.parquet"
        if not path.exists():
            evaluate = make_evaluator(cfg, alias, Mode.record)
            frame = loop._score(
                family, cfg, alias, evaluate, "shared", 0, xs, range(INDEX, INDEX + N_POINTS)
            )
            path.parent.mkdir(parents=True, exist_ok=True)
            frame.to_parquet(path, index=False)
        frame = pd.read_parquet(path)
        if not fit_path(alias).exists():
            print(alias, "evaluated, no fit yet")
            continue
        models[alias] = summarize(alias, frame)
        m = models[alias]
        print(alias, round(m["accuracy"], 3), round(m["own_fit"]["brier"], 3))
    out = ROOT / "reports" / "shared_holdout.json"
    old = json.loads(out.read_text())["models"] if out.exists() else {}
    report = {
        "n_points": N_POINTS,
        "design": "scrambled Sobol",
        "seed": cfg.global_seed + SEED_OFFSET,
        "task_index_base": INDEX,
        "max_tokens": cfg.settings.max_tokens,
        "models": old | models,
    }
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
