import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from pointbreak import stats
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.harness.evaluate import make_evaluator
from pointbreak.harness.types import Mode
from pointbreak.search import fit, loop

ROOT = Path(__file__).resolve().parent.parent
MODE = Mode(os.environ.get("POINTBREAK_MODE", Mode.replay))
N_PIPES = 52
PER_LEVEL = 6
INDEX = 100_000
FIXED_CROSSING = 0.3
LEVELS = {
    "crossing_rate": [0.0, 0.15, 0.3, 0.45, 0.6],
    "degradation": [0.0, 0.25, 0.5, 0.75, 1.0],
}


def unit(cfg, name: str, value: float) -> float:
    spec = cfg.params[name]
    return (value - spec.low) / (spec.high - spec.low)


def points(cfg) -> list[tuple[str, float, tuple[float, float, float], int]]:
    out = []
    for d, (dial, levels) in enumerate(LEVELS.items()):
        for lvl, value in enumerate(levels):
            cross = value if dial == "crossing_rate" else FIXED_CROSSING
            degr = value if dial == "degradation" else 0.0
            x = (
                unit(cfg, "n_pipes", N_PIPES),
                unit(cfg, "crossing_rate", cross),
                unit(cfg, "degradation", degr),
            )
            out += [(dial, value, x, INDEX + 1000 * d + 100 * lvl + r) for r in range(PER_LEVEL)]
    return out


def run_model(cfg, family, alias: str, path: Path) -> pd.DataFrame:
    pts = points(cfg)
    built = [loop._build(family, cfg, x, index) for _, _, x, index in pts]
    results = {r.task_id: r for r in make_evaluator(cfg, alias, MODE)([t for _, t in built])}
    rows = []
    for (dial, value, x, _), (used, task) in zip(pts, built, strict=True):
        res = results[task.task_id]
        rows.append(
            {
                "model": alias,
                "dial": dial,
                "level": value,
                "x_pipes": x[0],
                "x_cross": x[1],
                "x_degr": x[2],
                "index": used,
                "task_id": task.task_id,
                "n_pipes": task.params["n_pipes"],
                "correct": res.correct,
                "parse_fail": res.parse_fail,
            }
        )
    frame = pd.DataFrame(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path, index=False)
    return frame


def summarize(cfg, frame: pd.DataFrame) -> dict:
    out = {}
    for dial in LEVELS:
        rows = frame[frame["dial"] == dial]
        levels = []
        for value, g in rows.groupby("level"):
            k, n = int(g["correct"].sum()), len(g)
            levels.append(
                {
                    "value": float(value),
                    "n": n,
                    "correct": k,
                    "accuracy": k / n,
                    "wilson": list(stats.wilson(k, n)),
                    "parse_fail": int(g["parse_fail"].sum()),
                }
            )
        x = np.array([unit(cfg, dial, v) for v in rows["level"]])[:, None]
        y = rows["correct"].to_numpy(dtype=float)
        f = fit.fit_logit(x, y)
        out[dial] = {
            "levels": levels,
            "slope_per_range": float(f.coef[1]),
            "slope_ci95": f.ci[1].tolist(),
            "slope_se": float(f.se[1]),
            "method": "wald" if fit._wald(x, y) is not None else "penalised",
            "ci_includes_zero": bool(f.ci[1][0] <= 0 <= f.ci[1][1]),
        }
    return out


if __name__ == "__main__":
    cfg = load_config(ROOT / "config.extra.yaml")
    family = load_family(cfg)
    out = ROOT / "reports" / "sweeps.json"
    report = json.loads(out.read_text()) if out.exists() else {}
    models = report.get("models", {})
    for alias in sys.argv[1:]:
        path = ROOT / "runs" / "sweeps" / alias / "calls.parquet"
        frame = pd.read_parquet(path) if path.exists() else run_model(cfg, family, alias, path)
        models[alias] = summarize(cfg, frame)
        print(alias, {d: round(m["slope_per_range"], 2) for d, m in models[alias].items()})
    report = {
        "n_pipes": N_PIPES,
        "per_level": PER_LEVEL,
        "fixed": {
            "crossing_rate_in_degradation_sweep": FIXED_CROSSING,
            "degradation_in_crossing_sweep": 0.0,
        },
        "max_tokens": cfg.settings.max_tokens,
        "task_index_base": INDEX,
        "models": models,
    }
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
