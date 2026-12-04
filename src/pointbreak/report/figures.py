import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image
from scipy.special import expit

from ..config import Config
from ..io import png_bytes
from ..stats import wilson

WIDTH, HEIGHT = 8.0, 5.0
DPI = 100
GRID = np.linspace(0.0, 1.0, 50)
BINS = 8
CLEAN_MAX = 0.1
DEGRADED_MIN = 0.9
COLORS = ("#1f77b4", "#d62728", "#2ca02c", "#9467bd")


def _require(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(path)
    return path


def _load_json(path: Path) -> dict:
    return json.loads(_require(path).read_text())


def _unit(spec, value: float) -> float:
    return (value - spec.low) / (spec.high - spec.low)


def _natural(spec, value):
    return spec.low + value * (spec.high - spec.low)


def _figure() -> Figure:
    fig = Figure(figsize=(WIDTH, HEIGHT), dpi=DPI)
    FigureCanvasAgg(fig)
    return fig


def _save(fig: Figure, run_dir: Path, name: str) -> Path:
    fig.tight_layout()
    fig.canvas.draw()
    image = Image.fromarray(np.asarray(fig.canvas.buffer_rgba()))
    folder = run_dir / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_bytes(png_bytes(image))
    return path


def _panel_rows(calls: pd.DataFrame, degradation: float) -> pd.DataFrame:
    if degradation == 0.0:
        return calls[calls["x_degr"] <= CLEAN_MAX]
    return calls[calls["x_degr"] >= DEGRADED_MIN]


def _is_marked(pointbreak: dict, degradation: float, cfg: Config) -> bool:
    return (
        pointbreak["dial"] == "n_pipes"
        and pointbreak["status"] == "ok"
        and math.isclose(pointbreak["at"]["degradation"], degradation)
        and math.isclose(pointbreak["at"]["crossing_rate"], cfg.search.stop_crossing)
    )


def _binned_points(rows: pd.DataFrame, spec) -> tuple[list, list, list, list]:
    correct = rows["correct"].to_numpy(dtype=float)
    scaled = (rows["n_pipes"].to_numpy(dtype=float) - spec.low) / (spec.high - spec.low)
    slot = np.clip(np.floor(scaled * BINS).astype(int), 0, BINS - 1)
    edges = np.linspace(spec.low, spec.high, BINS + 1)
    centre, acc, low, high = [], [], [], []
    for b in range(BINS):
        hit = correct[slot == b]
        if len(hit) == 0:
            continue
        k, n = int(hit.sum()), len(hit)
        lo, hi = wilson(k, n)
        centre.append((edges[b] + edges[b + 1]) / 2)
        acc.append(k / n)
        low.append(lo)
        high.append(hi)
    return centre, acc, low, high


def _accuracy_panel(ax, cfg: Config, color: str, alias: str, fits: dict, rows, degradation):
    spec = cfg.params["n_pipes"]
    centre, acc, low, high = _binned_points(rows, spec)
    ax.errorbar(
        centre,
        acc,
        yerr=[np.subtract(acc, low), np.subtract(high, acc)],
        fmt="o",
        color=color,
        capsize=3,
    )
    x_cross = _unit(cfg.params["crossing_rate"], cfg.search.stop_crossing)
    coef = np.asarray(fits["coef"], dtype=float)
    z = coef[0] + coef[1] * GRID + coef[2] * x_cross + coef[3] * _unit(
        cfg.params["degradation"], degradation
    )
    ax.plot(_natural(spec, GRID), expit(z), color=color, label=alias)
    for pointbreak in fits["pointbreaks"]:
        if _is_marked(pointbreak, degradation, cfg):
            lo, hi = pointbreak["natural_ci95"]
            ax.hlines(0.5, lo, hi, color=color, linewidth=3)
            ax.plot(pointbreak["natural"], 0.5, "o", color=color)


def accuracy_figure(cfg: Config, run_dir: Path) -> Path:
    spec = cfg.params["n_pipes"]
    models = []
    for alias in cfg.vision_models():
        calls = pd.read_parquet(_require(run_dir / alias / "calls.parquet"))
        fits = _load_json(run_dir / alias / "fits.json")
        models.append((alias, calls, fits))

    fig = _figure()
    axes = fig.subplots(1, 2, sharey=True)
    titles = {0.0: "Clean (degradation 0)", 1.0: "Fully degraded (degradation 1)"}
    for ax, degradation in zip(axes, titles):
        ax.set_title(titles[degradation])
        for color, (alias, calls, fits) in zip(COLORS, models):
            rows = _panel_rows(calls, degradation)
            _accuracy_panel(ax, cfg, color, alias, fits, rows, degradation)
        ax.axhline(0.5, linestyle="--", color="grey", linewidth=1)
        ax.set_xlim(spec.low, spec.high)
        ax.set_ylim(0.0, 1.0)
        ax.set_xlabel("n_pipes")
    axes[0].set_ylabel("accuracy")
    axes[0].legend()
    return _save(fig, run_dir, "accuracy.png")


def contour_figure(cfg: Config, run_dir: Path) -> Path:
    spec = cfg.params["n_pipes"]
    degradation_spec = cfg.params["degradation"]
    x_cross = _unit(cfg.params["crossing_rate"], cfg.search.stop_crossing)
    fig = _figure()
    ax = fig.subplots()
    for color, alias in zip(COLORS, cfg.vision_models()):
        coef = np.asarray(_load_json(run_dir / alias / "fits.json")["coef"], dtype=float)
        if coef[1] == 0:
            continue
        x_pipes = -(coef[0] + coef[2] * x_cross + coef[3] * GRID) / coef[1]
        keep = (x_pipes >= 0.0) & (x_pipes <= 1.0)
        ax.plot(
            _natural(spec, x_pipes[keep]),
            _natural(degradation_spec, GRID[keep]),
            color=color,
            label=alias,
        )
    ax.set_xlim(spec.low, spec.high)
    ax.set_ylim(degradation_spec.low, degradation_spec.high)
    ax.set_xlabel("n_pipes")
    ax.set_ylabel("degradation")
    ax.legend()
    return _save(fig, run_dir, "contour.png")


def reliability_figure(cfg: Config, run_dir: Path) -> Path:
    calibration = _load_json(Path("reports") / "calibration.json")
    fig = _figure()
    ax = fig.subplots()
    ax.plot([0.0, 1.0], [0.0, 1.0], linestyle="--", color="grey", linewidth=1)
    for color, alias in zip(COLORS, cfg.vision_models()):
        bins = [b for b in calibration[alias]["bins"] if b["n"] > 0]
        predicted = [b["mean_p"] for b in bins]
        observed = [b["acc"] for b in bins]
        lower = [b["wilson"][0] for b in bins]
        upper = [b["wilson"][1] for b in bins]
        ax.errorbar(
            predicted,
            observed,
            yerr=np.clip([np.subtract(observed, lower), np.subtract(upper, observed)], 0, None),
            fmt="o-",
            color=color,
            capsize=3,
            label=alias,
        )
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xlabel("predicted probability")
    ax.set_ylabel("observed accuracy")
    ax.legend()
    return _save(fig, run_dir, "reliability.png")
