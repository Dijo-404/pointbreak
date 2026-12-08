import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

from ..config import load_config
from ..search import X_COLS
from ..search.fit import fit_logit_path, predict
from ..stats import brier, reliability_bins

RUNS = ("main", "extra")
REPORT = Path("reports") / "model_forms.json"
FORMS = ("additive", "interaction", "spline")
PAIRS = ((0, 1), (0, 2), (1, 2))
KNOTS = (0.1, 0.5, 0.9)
BINS = 4
BOOT = 2000
EPS = 1e-6
METHOD = (
    "Each form is a logistic regression on the model's search rows (phase != holdout). "
    "additive: the current fit. interaction: adds the three pairwise products of the dials. "
    "spline: restricted cubic spline per dial (knots 0.1, 0.5, 0.9 on the unit scale), linear "
    "beyond the outer knots. Held-out rows are the shared holdout (runs/shared_holdout) and the "
    "per-run holdout phase, pooled. heldout_sources gives each source's row count. Main-run "
    "holdout rows use config.yaml max_tokens (6000); shared rows were scored with "
    "config.extra.yaml (16000), so the pooled set mixes two truncation regimes. "
    "paired_brier_vs_additive: bootstrap CI of the mean Brier difference on the pooled "
    "held-out rows; a CI that excludes 0 is a difference."
)


def _spline_cols(x: np.ndarray) -> list[np.ndarray]:
    # shortcut: fixed unit knots, not data quantiles, because the dial design is Sobol-uniform
    t = KNOTS
    span = t[-1] - t[-2]

    def cube(u):
        return np.maximum(u, 0.0) ** 3

    cols = []
    for knot in t[:-2]:
        h = cube(x - knot) - cube(x - t[-2]) * (t[-1] - knot) / span
        cols.append((h + cube(x - t[-1]) * (t[-2] - knot) / span) / (t[-1] - t[0]) ** 2)
    return cols


def design(form: str, x: np.ndarray) -> np.ndarray:
    if form == "additive":
        return x
    if form == "interaction":
        return np.column_stack([x, *(x[:, i] * x[:, j] for i, j in PAIRS)])
    cols = [c for i in range(x.shape[1]) for c in (x[:, i], *_spline_cols(x[:, i]))]
    return np.column_stack(cols)


def _loglik(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, EPS, 1 - EPS)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _metrics(p: np.ndarray, y: np.ndarray) -> dict:
    return {
        "n": int(len(y)),
        "brier": brier(p.tolist(), y.astype(int).tolist()),
        "log_loss": -_loglik(p, y) / len(y),
        "reliability": reliability_bins(p.tolist(), y.astype(int).tolist(), bins=BINS),
    }


def _paired(y: np.ndarray, base: np.ndarray, other: np.ndarray, seed: int) -> dict:
    diff = (other - y) ** 2 - (base - y) ** 2
    idx = np.random.default_rng(seed).integers(0, len(y), (BOOT, len(y)))
    lo, hi = np.percentile(diff[idx].mean(axis=1), [2.5, 97.5])
    return {"n": int(len(y)), "mean_brier_diff": float(diff.mean()), "ci95": [lo, hi]}


def discover(root: Path = Path("runs")) -> dict[str, str]:
    found: dict[str, str] = {}
    for run in RUNS:
        for path in sorted((root / run).glob("*/calls.parquet")):
            found.setdefault(path.parent.name, run)
    return found


def model_entry(calls: pd.DataFrame, shared: pd.DataFrame | None, seed: int) -> dict:
    train = calls[calls["phase"] != "holdout"]
    x = train[list(X_COLS)].to_numpy(dtype=float)
    y = train["correct"].to_numpy(dtype=float)
    parts = [shared] if shared is not None else []
    held = pd.concat([*parts, calls[calls["phase"] == "holdout"]], ignore_index=True)
    hx = held[list(X_COLS)].to_numpy(dtype=float)
    hy = held["correct"].to_numpy(dtype=float)

    coefs, forms, held_p = {}, {}, {}
    for form in FORMS:
        fitted, path = fit_logit_path(design(form, x), y)
        coefs[form] = fitted.coef
        held_p[form] = predict(fitted.coef, design(form, hx))
        forms[form] = {
            "fit_path": path,
            "in_sample_log_loss": -_loglik(predict(fitted.coef, design(form, x)), y) / len(y),
            "heldout": _metrics(held_p[form], hy) if len(hy) else None,
        }

    lr_stat = 2 * (
        _loglik(predict(coefs["interaction"], design("interaction", x)), y)
        - _loglik(predict(coefs["additive"], design("additive", x)), y)
    )
    entry = {
        "n_train": int(len(y)),
        "n_heldout": int(len(hy)),
        "heldout_sources": {
            "run_holdout": int((calls["phase"] == "holdout").sum()),
            "shared": 0 if shared is None else int(len(shared)),
        },
        "forms": forms,
        "lr_interaction_in_sample": {
            "stat": lr_stat,
            "df": len(PAIRS),
            "p_value": float(chi2.sf(lr_stat, df=len(PAIRS))),
        },
        "paired_brier_vs_additive": None,
        "differs": [],
        "verdict": "no held-out rows; forms not compared",
    }
    if not len(hy):
        return entry
    paired = {form: _paired(hy, held_p["additive"], held_p[form], seed) for form in FORMS[1:]}
    differs = [f for f, s in paired.items() if s["ci95"][0] > 0 or s["ci95"][1] < 0]
    entry.update(paired_brier_vs_additive=paired, differs=differs)
    if differs:
        entry["verdict"] = f"{', '.join(differs)} differs from additive (held-out n={len(hy)})"
    else:
        entry["verdict"] = f"cannot tell forms apart: Brier CIs include 0 (held-out n={len(hy)})"
    return entry


def overall(models: dict) -> str:
    compared = {a: m for a, m in models.items() if m["n_heldout"]}
    if not compared:
        return "no model has held-out rows; the data cannot compare the forms"
    sizes = sorted({m["n_heldout"] for m in compared.values()})
    n = f"n={sizes[0]}" if len(sizes) == 1 else f"n={sizes[0]} to {sizes[-1]}"
    apart = [a for a, m in compared.items() if m["differs"]]
    if not apart:
        return (
            f"The data cannot tell the three forms apart: for {len(compared)} models with "
            f"held-out {n} each, every paired Brier CI includes 0."
        )
    named = ", ".join(f"{a} (n={compared[a]['n_heldout']})" for a in apart)
    return (
        f"Forms differ on held-out data for {named}; two uncorrected paired comparisons per "
        "model, so treat a single flag as weak evidence."
    )


def run(root: Path = Path("runs")) -> dict:
    seed = load_config("config.yaml").global_seed
    models = {}
    for alias, run_name in discover(root).items():
        calls = pd.read_parquet(root / run_name / alias / "calls.parquet")
        shared_path = root / "shared_holdout" / alias / "calls.parquet"
        shared = pd.read_parquet(shared_path) if shared_path.is_file() else None
        models[alias] = {"run": run_name} | model_entry(calls, shared, seed)
    report = {"method": METHOD, "verdict": overall(models), "models": models}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main() -> None:
    print(run()["verdict"])


if __name__ == "__main__":
    main()
