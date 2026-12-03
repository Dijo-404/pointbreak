import numpy as np
import pandas as pd

from ..build import decode
from ..families.base import ParamSpec
from . import X_COLS


def simulate(
    coef: list[float],
    specs: dict[str, ParamSpec],
    n_fit: int = 144,
    n_holdout: int = 24,
    seed: int = 0,
    model: str = "sim",
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    n = n_fit + n_holdout
    x = rng.random((n, len(X_COLS)))
    p = 1 / (1 + np.exp(-(coef[0] + x @ np.asarray(coef[1:]))))
    frame = pd.DataFrame(
        [decode(tuple(row), specs) for row in x],
    )
    frame.insert(0, "model", model)
    for i, col in enumerate(X_COLS):
        frame[col] = x[:, i]
    frame["phase"] = ["sobol"] * 48 + ["adaptive"] * (n_fit - 48) + ["holdout"] * n_holdout
    frame["round"] = [0] * 48 + [1 + i // 24 for i in range(n_fit - 48)] + [0] * n_holdout
    frame["index"] = range(n)
    frame["task_id"] = [f"sim{i:012d}" for i in range(n)]
    frame["correct"] = rng.random(n) < p
    frame["parse_fail"] = False
    frame["jaccard"] = frame["correct"].astype(float)
    frame["parsed"] = None
    frame["cached"] = False
    return frame
