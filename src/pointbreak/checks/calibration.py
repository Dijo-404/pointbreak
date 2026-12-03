import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import stats
from ..config import Config
from ..search import X_COLS
from ..search.fit import predict
from .blind import merge_report

REPORT = Path("reports") / "calibration.json"
BINS = 4


def calibration(cfg: Config, run: str) -> dict:
    entries = {}
    for alias in cfg.vision_models():
        base = Path("runs") / run / alias
        coef = np.array(json.loads((base / "fits.json").read_text())["coef"])
        calls = pd.read_parquet(base / "calls.parquet")
        holdout = calls[calls["phase"] == "holdout"]
        if holdout.empty:
            raise ValueError(f"no holdout rows for {alias} in run {run}")
        p = predict(coef, holdout[X_COLS].to_numpy(dtype=float)).tolist()
        y = holdout["correct"].astype(int).tolist()
        entries[alias] = {
            "n": len(holdout),
            "brier": stats.brier(p, y),
            "bins": stats.reliability_bins(p, y, bins=BINS),
        }
    merge_report(REPORT, entries)
    return entries
