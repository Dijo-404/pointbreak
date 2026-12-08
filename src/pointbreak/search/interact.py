import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

from ..config import Config, load_config
from . import X_COLS
from .fit import fit_logit, predict

REPORT = Path("reports/interaction.json")
ALPHA = 0.05
EPS = 1e-12


def _loglik(x: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(predict(fit_logit(x, y).coef, x), EPS, 1 - EPS)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _test(calls: pd.DataFrame) -> dict:
    rows = calls[calls["phase"] != "holdout"]
    x = rows[X_COLS].to_numpy(dtype=float)
    y = rows["correct"].to_numpy(dtype=float)
    product = rows["x_pipes"].to_numpy(dtype=float) * rows["x_degr"].to_numpy(dtype=float)
    stat = 2 * (_loglik(np.column_stack([x, product]), y) - _loglik(x, y))
    p_value = float(chi2.sf(stat, df=1))
    return {"lr_stat": stat, "p_value": p_value, "keep": p_value < ALPHA}


def run(cfg: Config, run: str) -> dict:
    result = {}
    for alias in cfg.vision_models():
        path = Path("runs") / run / alias / "calls.parquet"
        if not path.is_file():
            raise FileNotFoundError(f"no calls for {alias}: {path}")
        result[alias] = _test(pd.read_parquet(path))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


if __name__ == "__main__":
    run(load_config("config.yaml"), "main")
