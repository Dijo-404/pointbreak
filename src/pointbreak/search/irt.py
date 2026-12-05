import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from ..config import Config

BENCHMARK = Path("benchmark/v1")
REPORT = Path("reports/irt.json")
TIERS = ["easy", "frontier", "beyond"]
QUAD_POINTS = 31
SD_LOG_A = 1.0
SD_B = 2.0


def _item_ids() -> list[str]:
    return sorted(
        json.loads(path.read_text())["task_id"]
        for tier in TIERS
        for path in (BENCHMARK / tier).glob("*/task.json")
    )


def build_responses(cfg: Config, run: str) -> list[dict]:
    items = set(_item_ids())
    aliases = cfg.vision_models()
    frames = []
    for alias in aliases:
        calls = pd.read_parquet(
            Path("runs") / run / alias / "calls.parquet", columns=["task_id", "index", "correct"]
        )
        calls = calls[calls["task_id"].isin(items)].sort_values("index")
        calls = calls.drop_duplicates("task_id", keep="first")
        frames.append(calls.assign(subject_id=alias))
    if not frames:
        return []
    both = pd.concat(frames)
    answered = both.groupby("task_id")["subject_id"].nunique()
    both = both[both["task_id"].isin(answered[answered == len(aliases)].index)]
    rows = [
        {"subject_id": s, "item_id": t, "response": int(c)}
        for s, t, c in zip(both["subject_id"], both["task_id"], both["correct"])
    ]
    return sorted(rows, key=lambda r: (r["item_id"], r["subject_id"]))


def fit_2pl(rows: list[dict]) -> dict[str, float]:
    subjects = sorted({r["subject_id"] for r in rows})
    items = sorted({r["item_id"] for r in rows})
    y = np.zeros((len(subjects), len(items)))
    for r in rows:
        y[subjects.index(r["subject_id"]), items.index(r["item_id"])] = r["response"]
    nodes, weights = np.polynomial.hermite_e.hermegauss(QUAD_POINTS)
    log_w = np.log(weights / weights.sum())
    ni = len(items)

    def neg_log_post(x: np.ndarray) -> float:
        b, log_a = x[:ni], x[ni:]
        eta = np.exp(log_a)[:, None] * (nodes[None, :] - b[:, None])
        loglik = y @ -np.logaddexp(0, -eta) + (1 - y) @ -np.logaddexp(0, eta)
        marginal = np.logaddexp.reduce(loglik + log_w, axis=1)
        return -marginal.sum() + 0.5 * np.sum(b**2) / SD_B**2 + 0.5 * np.sum(log_a**2) / SD_LOG_A**2

    fit = minimize(neg_log_post, np.zeros(2 * ni), method="L-BFGS-B")
    if not fit.success:
        raise RuntimeError(f"IRT fit did not converge: {fit.message}")
    return {item: float(d) for item, d in zip(items, fit.x[:ni])}


def run(cfg: Config, run: str) -> dict:
    rows = build_responses(cfg, run)
    if not rows:
        raise ValueError(f"no benchmark item has a response from every vision model in runs/{run}")
    difficulty = fit_2pl(rows)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(difficulty, indent=2, sort_keys=True) + "\n")
    return difficulty
