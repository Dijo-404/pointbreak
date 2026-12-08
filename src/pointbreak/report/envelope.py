import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Patch
from PIL import Image

from ..config import Config, load_config
from ..io import png_bytes
from ..search import X_COLS
from ..search.fit import (
    DIAL,
    _natural,
    _unit,
    bootstrap_fits,
    fit_logit,
    pointbreak,
    pointbreak_ci,
    predict,
)
from ..stats import wilson

REPORT = Path("reports") / "reliability_envelope.json"
TARGETS = (0.9, 0.75, 0.5)
AUTOMATE, FRONTIER = 0.9, 0.5
GRID = 60
MIN_FIT = 96
DEGRADATIONS = (0.0, 1.0)
REGION_COLORS = {"high_reliability": "#2ca02c", "uncertain": "#ff7f0e", "unreliable": "#d62728"}
COLORS = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#8c564b", "#e377c2", "#17becf", "#7f7f7f")
DISCLAIMER = (
    "Illustrative thresholds derived from the logistic fits. They are not an independently "
    "validated deployment policy."
)
RISK_NOTE = (
    "Risk-coverage is computed on the model's held-out calls (n=24 per model) and is rough: "
    "each curve point rests on a handful of calls."
)
ESCALATION = {"high_reliability": "automate", "uncertain": "review", "unreliable": "escalate"}
ESCALATION_NOTE = (
    "Illustrative human-escalation policy: automate in the high_reliability region, send the "
    "uncertain region to review, escalate above the research frontier. Derived from the bounds "
    "below; not a validated policy."
)
METHOD = (
    "n_pipes at which the fitted accuracy falls to each target, with the 95% percentile "
    "bootstrap interval of search/fit.py (pointbreak_ci). p = 0.5 is the research frontier. "
    "p = 0.9 is a policy example, not a measured guarantee. Values outside the tested n_pipes "
    "range are clipped to it and flagged below_range or above_range. high_reliability: "
    "n_pipes <= lower CI bound of the 0.9 point (conservative). unreliable: n_pipes > the 0.5 "
    "point. uncertain: in between. automate_certified is false when the 0.9 lower bound is "
    "below the tested range, or the fit has no holdout phase or fewer than MIN_FIT rows, so no "
    "automate region is claimed."
)


def _round(values, digits: int = 4) -> list:
    return [round(float(v), digits) for v in values]


def _clipped(spec, unit: float) -> tuple[float, str | None]:
    value = _natural(spec, unit)
    if value < spec.low:
        return float(spec.low), "below_range"
    if value > spec.high:
        return float(spec.high), "above_range"
    return float(value), None


def target_entry(coef, boots, others: dict[int, float], target: float, spec) -> dict:
    entry = {
        "x_star": None,
        "natural": None,
        "ci95": None,
        "natural_ci95": None,
        "flags": None,
        "status": "no_frontier",
    }
    x_star = pointbreak(coef, 0, others, target) if boots else None
    ci = pointbreak_ci(boots, 0, others, target) if x_star is not None else None
    if ci is not None:
        natural, natural_flag = _clipped(spec, x_star)
        (lo, lo_flag), (hi, hi_flag) = _clipped(spec, ci[0]), _clipped(spec, ci[1])
        entry.update(
            x_star=x_star,
            natural=natural,
            ci95=list(ci),
            natural_ci95=[lo, hi],
            flags={"natural": natural_flag, "lower": lo_flag, "upper": hi_flag},
            status="ok" if 0.0 <= x_star <= 1.0 else "out_of_range",
        )
    return entry


def regions(targets: dict, spec, trusted: bool) -> dict:
    automate, frontier = targets[str(AUTOMATE)], targets[str(FRONTIER)]
    if automate["natural_ci95"] is None or frontier["natural"] is None:
        return {
            "automate_max_pipes": None,
            "frontier_pipes": None,
            "automate_certified": None,
            "regions": None,
            "escalation": None,
        }
    frontier_n = frontier["natural"]
    certified = trusted and automate["flags"]["lower"] != "below_range"
    safe = min(automate["natural_ci95"][0], frontier_n)

    def span(lo, hi):
        a, b = max(lo, spec.low), min(hi, spec.high)
        return [a, b] if a < b else None

    found = {
        "high_reliability": span(spec.low, safe) if certified else None,
        "uncertain": span(safe, frontier_n),
        "unreliable": span(frontier_n, spec.high),
    }
    return {
        "automate_max_pipes": safe,
        "frontier_pipes": frontier_n,
        "automate_certified": certified,
        "regions": found,
        "escalation": {ESCALATION[name]: bounds for name, bounds in found.items()},
    }


def classify(n_pipes: float, setting: dict) -> str | None:
    if setting["automate_max_pipes"] is None:
        return None
    if setting["automate_certified"] and n_pipes <= setting["automate_max_pipes"]:
        return "high_reliability"
    return "unreliable" if n_pipes > setting["frontier_pipes"] else "uncertain"


def risk_coverage(calls: pd.DataFrame, coef: np.ndarray) -> dict | None:
    held = calls[calls["phase"] == "holdout"]
    if held.empty:
        return None
    p = predict(coef, held[list(X_COLS)].to_numpy(dtype=float))
    y = held["correct"].to_numpy(dtype=float)
    order = np.argsort(-p, kind="stable")
    p, y = p[order], y[order]
    n = len(y)
    errors = np.cumsum(1.0 - y)
    curve = [
        {
            "accepted": i,
            "coverage": i / n,
            "risk": float(errors[i - 1] / i),
            "min_p_hat": float(p[i - 1]),
        }
        for i in range(1, n + 1)
    ]
    at = {}
    for target in TARGETS:
        m = int((p >= target).sum())
        k = int(errors[m - 1]) if m else 0
        at[str(target)] = {
            "accepted": m,
            "coverage": m / n,
            "errors": k,
            "risk": k / m if m else None,
            "risk_wilson95": list(wilson(k, m)) if m else None,
        }
    return {"n": n, "note": RISK_NOTE, "curve": curve, "at_p_hat": at}


def _curve(coef, boots, others: dict[int, float], spec) -> dict:
    grid = np.linspace(0.0, 1.0, GRID)
    rows = np.column_stack([grid, np.full(GRID, others[1]), np.full(GRID, others[2])])
    out = {"n_pipes": _round(_natural(spec, grid), 3), "p_hat": _round(predict(coef, rows))}
    if boots:
        band = np.array([predict(b.coef, rows) for b in boots])
        lo, hi = np.percentile(band, [2.5, 97.5], axis=0)
        out.update(lo=_round(lo), hi=_round(hi))
    return out


def model_envelope(calls: pd.DataFrame, cfg: Config) -> dict:
    rows = calls[calls["phase"] != "holdout"]
    x = rows[list(X_COLS)].to_numpy(dtype=float)
    y = rows["correct"].to_numpy(dtype=float)
    point = fit_logit(x, y)
    spec = cfg.params[DIAL]
    trusted = bool((calls["phase"] == "holdout").any()) and len(y) >= MIN_FIT
    lo, hi = point.ci[1]
    has_frontier = not (lo <= 0 <= hi) and point.coef[1] < 0
    boots = bootstrap_fits(x, y, cfg.search.bootstrap, cfg.global_seed) if has_frontier else []
    crossing = _unit(cfg.params["crossing_rate"], cfg.search.stop_crossing)

    settings = []
    for degradation in DEGRADATIONS:
        others = {1: crossing, 2: _unit(cfg.params["degradation"], degradation)}
        targets = {str(t): target_entry(point.coef, boots, others, t, spec) for t in TARGETS}
        settings.append(
            {
                "at": {"crossing_rate": cfg.search.stop_crossing, "degradation": degradation},
                "targets": targets,
                **regions(targets, spec, trusted),
                "curve": _curve(point.coef, boots, others, spec),
            }
        )
    return {
        "n_fit": int(len(y)),
        "n_pipes_range": [spec.low, spec.high],
        "coef": point.coef.tolist(),
        "settings": settings,
        "risk_coverage": risk_coverage(calls, point.coef),
    }


def _matches_fits(entry: dict, fits: dict) -> bool:
    if not np.allclose(entry["coef"], fits["coef"]):
        return False
    for setting, pb in zip(entry["settings"], fits["pointbreaks"], strict=True):
        mine = setting["targets"][str(FRONTIER)]
        if (mine["x_star"], mine["ci95"], mine["status"]) != (
            pb["x_star"],
            pb["ci95"],
            pb["status"],
        ):
            return False
    return True


def discover(root: Path, run: str) -> list[str]:
    folder = root / run
    return (
        sorted(
            p.name
            for p in folder.iterdir()
            if (p / "fits.json").exists() and (p / "calls.parquet").exists()
        )
        if folder.is_dir()
        else []
    )


def run_envelope(cfg: Config, run: str, root: Path = Path("runs")) -> dict:
    models = {}
    for alias in discover(root, run):
        folder = root / run / alias
        entry = model_envelope(pd.read_parquet(folder / "calls.parquet"), cfg)
        entry["matches_fits_json"] = _matches_fits(
            entry, json.loads((folder / "fits.json").read_text())
        )
        models[alias] = entry
    return models


def _panel(ax, alias: str, color: str, setting: dict, spec) -> None:
    for name, span in (setting["regions"] or {}).items():
        if span:
            ax.axvspan(*span, color=REGION_COLORS[name], alpha=0.12, lw=0)
    curve = setting["curve"]
    if "lo" in curve:
        ax.fill_between(curve["n_pipes"], curve["lo"], curve["hi"], color=color, alpha=0.2, lw=0)
    ax.plot(curve["n_pipes"], curve["p_hat"], color=color)
    for target in (AUTOMATE, FRONTIER):
        ax.axhline(target, color="0.4", ls="--", lw=0.8)
    for t, entry in setting["targets"].items():
        if entry["natural"] is not None and float(t) in (AUTOMATE, FRONTIER):
            ax.hlines(float(t), *entry["natural_ci95"], color=color, lw=3)
            ax.plot(entry["natural"], float(t), "o", color=color)
    ax.set_xlim(spec.low, spec.high)
    ax.set_ylim(0, 1)
    ax.set_title(f"{alias}, degradation {setting['at']['degradation']:g}", fontsize=10)


def envelope_figure(models: dict, spec, path: Path) -> Path:
    panels = [(a, s) for a, e in models.items() for s in e["settings"]]
    crossing = panels[0][1]["at"]["crossing_rate"]
    cols = 2 if len(panels) <= 4 else 4
    rows = -(-len(panels) // cols)
    fig = Figure(figsize=(4.2 * cols, 3.2 * (rows + 1) + 0.6), dpi=100)
    FigureCanvasAgg(fig)
    grid = fig.add_gridspec(rows + 1, cols)
    colors = {a: COLORS[i % len(COLORS)] for i, a in enumerate(models)}
    for i, (alias, setting) in enumerate(panels):
        ax = fig.add_subplot(grid[i // cols, i % cols])
        _panel(ax, alias, colors[alias], setting, spec)
        if i % cols == 0:
            ax.set_ylabel("predicted accuracy")
        if i // cols == rows - 1 or i + cols >= len(panels):
            ax.set_xlabel("n_pipes")
    handles = [
        Patch(color=c, alpha=0.3, label=n.replace("_", " ")) for n, c in REGION_COLORS.items()
    ]
    fig.axes[0].legend(handles=handles, fontsize=7, loc="lower left")

    ax = fig.add_subplot(grid[rows, :])
    for alias, entry in models.items():
        rc = entry["risk_coverage"]
        if rc:
            ax.plot(
                [c["coverage"] for c in rc["curve"]],
                [c["risk"] for c in rc["curve"]],
                "o-",
                ms=3,
                color=colors[alias],
                label=f"{alias} (n={rc['n']})",
            )
    ax.set_xlabel("fraction auto-accepted (highest predicted accuracy first)")
    ax.set_ylabel("error rate among accepted")
    ax.set_title("Risk versus coverage on held-out calls (rough)", fontsize=10)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1)
    ax.legend(fontsize=8)
    fig.text(
        0.5,
        0.012,
        f"Curves: fitted accuracy at crossing rate {crossing:g} with 95% bootstrap band; dashed "
        "lines mark p=0.9 (policy example, not a guarantee) and p=0.5 (research frontier); bars "
        "are 95% CIs of the n_pipes points, clipped to the tested range.\n"
        f"{DISCLAIMER}\n{RISK_NOTE}",
        ha="center",
        va="bottom",
        fontsize=7,
    )
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    fig.canvas.draw()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes(Image.fromarray(np.asarray(fig.canvas.buffer_rgba()))))
    return path


def write_report(
    cfg: Config, runs: list[str], root: Path = Path("runs"), report: Path = REPORT
) -> dict:
    data = json.loads(report.read_text()) if report.exists() else {}
    data.update(
        disclaimer=DISCLAIMER,
        method=METHOD,
        risk_coverage_note=RISK_NOTE,
        escalation_note=ESCALATION_NOTE,
    )
    data.setdefault("runs", {})
    spec = cfg.params[DIAL]
    for run in runs:
        models = run_envelope(cfg, run, root)
        if not models:
            continue
        data["runs"][run] = models
        envelope_figure(models, spec, root / run / "figures" / "envelope.png")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    return data


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="python -m pointbreak.report.envelope")
    ap.add_argument("--run", action="append", help="run name under runs/; default: all with fits")
    ap.add_argument("--config", default="config.yaml")
    args = ap.parse_args(argv)
    root = Path("runs")
    runs = args.run or sorted(
        p.name for p in root.iterdir() if p.is_dir() and discover(root, p.name)
    )
    write_report(load_config(args.config), runs, root)


if __name__ == "__main__":
    main()
