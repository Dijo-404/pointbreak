import warnings

import numpy as np
from scipy.stats import qmc

from .fit import predict


def initial_points(n: int, seed: int) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="The balance properties")
        return qmc.Sobol(d=3, scramble=True, seed=seed).random(n)


def holdout_points(n: int, seed: int) -> np.ndarray:
    return np.random.default_rng(seed).random((n, 3))


def next_batch(
    boot_coefs: np.ndarray,
    k: int,
    min_dist: float,
    seed: int,
    candidates: int = 4096,
    lam: float = 1.0,
) -> np.ndarray:
    cand = qmc.Sobol(d=3, scramble=True, seed=seed).random(candidates)
    preds = np.stack([predict(c, cand) for c in boot_coefs])
    p = preds.mean(0)
    score = p * (1 - p) + lam * preds.std(0)

    chosen: list[int] = []
    for i in np.argsort(-score, kind="stable"):
        if all(np.linalg.norm(cand[i] - cand[j]) >= min_dist for j in chosen):
            chosen.append(int(i))
            if len(chosen) == k:
                break
    if len(chosen) < k:
        raise ValueError(f"only {len(chosen)} of {k} points pass min_dist={min_dist}")
    return cand[chosen]
