import numpy as np


def initial_points(n: int, seed: int) -> np.ndarray:
    raise NotImplementedError


def holdout_points(n: int, seed: int) -> np.ndarray:
    raise NotImplementedError


def next_batch(
    boot_coefs: np.ndarray,
    k: int,
    min_dist: float,
    seed: int,
    candidates: int = 4096,
    lam: float = 1.0,
) -> np.ndarray:
    raise NotImplementedError
