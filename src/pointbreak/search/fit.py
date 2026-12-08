import json
import math
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize
from scipy.special import expit

from ..config import Config
from . import X_COLS

PENALTY = 1.0
Z95 = 1.96
MAX_BOOT_FAILS = 0.2
DIAL = "n_pipes"


@dataclass
class Fit:
    coef: np.ndarray
    se: np.ndarray
    ci: np.ndarray
    n: int


def _design(x: np.ndarray) -> np.ndarray:
    return sm.add_constant(x, has_constant="add")


def _make(coef: np.ndarray, se: np.ndarray, n: int) -> Fit:
    coef = np.asarray(coef, dtype=float)
    se = np.asarray(se, dtype=float)
    return Fit(coef, se, np.column_stack([coef - Z95 * se, coef + Z95 * se]), n)


def _is_finite(fit: Fit) -> bool:
    return all(np.isfinite(a).all() for a in (fit.coef, fit.se, fit.ci))


def _wald(x: np.ndarray, y: np.ndarray) -> Fit | None:
    # statsmodels raises several error types on degenerate data, so any failure means no Wald fit
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = sm.Logit(y, _design(x)).fit(disp=0)
    except Exception:
        return None
    if not res.mle_retvals.get("converged", False):
        return None
    fit = _make(res.params, res.bse, len(y))
    return fit if _is_finite(fit) else None


def _penalised(x: np.ndarray, y: np.ndarray) -> Fit:
    X = _design(x)
    pen = np.r_[0.0, np.full(X.shape[1] - 1, PENALTY)]

    def objective(b: np.ndarray) -> tuple[float, np.ndarray]:
        z = X @ b
        p = expit(z)
        loss = -np.sum(y * z - np.logaddexp(0.0, z)) + 0.5 * np.sum(pen * b * b)
        return loss, X.T @ (p - y) + pen * b

    b = minimize(objective, np.zeros(X.shape[1]), jac=True, method="BFGS").x
    p = expit(X @ b)
    hessian = X.T @ (X * (p * (1 - p))[:, None]) + np.diag(pen)
    se = np.sqrt(np.clip(np.diag(np.linalg.pinv(hessian)), 0.0, None))
    return _make(b, se, len(y))


def fit_logit_path(x: np.ndarray, y: np.ndarray) -> tuple[Fit, str]:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    fit = _wald(x, y)
    return (fit, "wald") if fit is not None else (_penalised(x, y), "penalised")


def fit_logit(x: np.ndarray, y: np.ndarray) -> Fit:
    return fit_logit_path(x, y)[0]


def bootstrap_fits(x: np.ndarray, y: np.ndarray, n: int, seed: int) -> list[Fit]:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    rng = np.random.default_rng(seed)
    rows = len(y)
    fits = []
    for _ in range(n):
        idx = rng.integers(0, rows, rows)
        fit = _wald(x[idx], y[idx])
        if fit is not None:
            fits.append(fit)
    if n - len(fits) <= MAX_BOOT_FAILS * n:
        return fits
    # Too many resamples failed, so fall back to a parametric bootstrap from the point fit.
    p = predict(fit_logit(x, y).coef, x)
    return [fit_logit(x, (rng.random(rows) < p).astype(float)) for _ in range(n)]


def predict(coef: np.ndarray, x: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-(coef[0] + x @ coef[1:])))


def pointbreak(
    coef: np.ndarray, dial: int, others: dict[int, float], target: float = 0.5
) -> float | None:
    denom = coef[dial + 1]
    if denom == 0:
        return None
    rest = sum(coef[j + 1] * v for j, v in others.items() if j != dial)
    shift = math.log(target / (1 - target))
    return float(-(coef[0] + rest - shift) / denom)


def pointbreak_ci(
    boots: list[Fit], dial: int, others: dict[int, float], target: float = 0.5
) -> tuple[float, float] | None:
    vals = [pointbreak(b.coef, dial, others, target) for b in boots]
    vals = [v for v in vals if v is not None and np.isfinite(v)]
    if len(vals) < 2:
        return None
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(lo), float(hi)


def _unit(spec, value: float) -> float:
    return (value - spec.low) / (spec.high - spec.low)


def _natural(spec, value: float) -> float:
    return spec.low + value * (spec.high - spec.low)


def fit_run(calls: pd.DataFrame, cfg: Config) -> dict:
    rows = calls[calls["phase"] != "holdout"]
    x = rows[list(X_COLS)].to_numpy(dtype=float)
    y = rows["correct"].to_numpy(dtype=float)
    point, path = fit_logit_path(x, y)
    spec = cfg.params[DIAL]
    crossing = _unit(cfg.params["crossing_rate"], cfg.search.stop_crossing)
    lo, hi = point.ci[1]
    has_frontier = not (lo <= 0 <= hi)
    boots = bootstrap_fits(x, y, cfg.search.bootstrap, cfg.global_seed) if has_frontier else []

    pointbreaks = []
    for degradation in (0.0, 1.0):
        others = {1: crossing, 2: _unit(cfg.params["degradation"], degradation)}
        entry = {
            "dial": DIAL,
            "at": {"crossing_rate": cfg.search.stop_crossing, "degradation": degradation},
            "x_star": None,
            "natural": None,
            "ci95": None,
            "natural_ci95": None,
            "status": "no_frontier",
        }
        x_star = pointbreak(point.coef, 0, others) if has_frontier else None
        ci = pointbreak_ci(boots, 0, others) if x_star is not None else None
        if ci is not None:
            entry.update(
                x_star=x_star,
                natural=_natural(spec, x_star),
                ci95=list(ci),
                natural_ci95=[_natural(spec, ci[0]), _natural(spec, ci[1])],
                status="ok" if 0.0 <= x_star <= 1.0 else "out_of_range",
            )
        pointbreaks.append(entry)

    return {
        "model": str(calls["model"].iloc[0]),
        "n": int(len(y)),
        "coef": point.coef.tolist(),
        "se": point.se.tolist(),
        "ci95": point.ci.tolist(),
        "fit_path": path,
        "pointbreaks": pointbreaks,
    }


def fit_dir(cfg: Config, run: str, root: Path = Path("runs")) -> None:
    from .loop import read_calls

    for alias in cfg.vision_models():
        folder = root / run / alias
        if not (folder / "calls.parquet").exists():
            continue
        result = fit_run(read_calls(folder / "calls.parquet", cfg.family), cfg)
        (folder / "fits.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
