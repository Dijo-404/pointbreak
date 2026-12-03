from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config


@dataclass
class Fit:
    coef: np.ndarray
    se: np.ndarray
    ci: np.ndarray
    n: int


def fit_logit(x: np.ndarray, y: np.ndarray) -> Fit:
    raise NotImplementedError


def bootstrap_fits(x: np.ndarray, y: np.ndarray, n: int, seed: int) -> list[Fit]:
    raise NotImplementedError


def predict(coef: np.ndarray, x: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-(coef[0] + x @ coef[1:])))


def pointbreak(coef: np.ndarray, dial: int, others: dict[int, float]) -> float | None:
    raise NotImplementedError


def pointbreak_ci(
    boots: list[Fit], dial: int, others: dict[int, float]
) -> tuple[float, float] | None:
    raise NotImplementedError


def fit_run(calls: pd.DataFrame, cfg: Config) -> dict:
    raise NotImplementedError


def fit_dir(cfg: Config, run: str, root: Path = Path("runs")) -> None:
    raise NotImplementedError
