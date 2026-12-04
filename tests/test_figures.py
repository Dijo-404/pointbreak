import json
import struct
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.config import load_config
from pointbreak.report import figures
from pointbreak.search.sim import simulate
from pointbreak.stats import reliability_bins

COEF = {"haiku": [1.0, -2.0, 0.5, -3.0], "luna": [0.5, -1.0, 0.0, -2.0]}
RUN = "main"
SIZE = (int(figures.WIDTH * figures.DPI), int(figures.HEIGHT * figures.DPI))
FIGURES = [
    (figures.accuracy_figure, "accuracy.png"),
    (figures.contour_figure, "contour.png"),
    (figures.reliability_figure, "reliability.png"),
]


@pytest.fixture
def cfg():
    return load_config(Path(__file__).parents[1] / "config.yaml")


def _pointbreak(degradation, status="ok"):
    if status == "no_frontier":
        return {
            "dial": "n_pipes",
            "at": {"crossing_rate": 0.3, "degradation": degradation},
            "x_star": None,
            "natural": None,
            "ci95": None,
            "natural_ci95": None,
            "status": status,
        }
    return {
        "dial": "n_pipes",
        "at": {"crossing_rate": 0.3, "degradation": degradation},
        "x_star": 0.4,
        "natural": 24.0,
        "ci95": [0.3, 0.5],
        "natural_ci95": [20.0, 28.0],
        "status": status,
    }


def _fits(alias, pointbreaks):
    return {
        "model": alias,
        "n": 144,
        "coef": COEF[alias],
        "se": [0.1, 0.1, 0.1, 0.1],
        "ci95": [[c - 0.2, c + 0.2] for c in COEF[alias]],
        "pointbreaks": pointbreaks,
    }


def _write_inputs(run_dir: Path, cfg, pointbreaks):
    for alias in cfg.vision_models():
        folder = run_dir / alias
        folder.mkdir(parents=True)
        frame = simulate(COEF[alias], cfg.params, seed=3, model=alias)
        frame.to_parquet(folder / "calls.parquet")
        fits = _fits(alias, pointbreaks[alias])
        (folder / "fits.json").write_text(json.dumps(fits, indent=2, sort_keys=True) + "\n")
    p = [0.3, 0.4, 0.6, 0.7, 0.9]
    y = [0, 1, 1, 0, 1]
    calibration = {
        alias: {"n": len(p), "brier": 0.2, "bins": reliability_bins(p, y)}
        for alias in cfg.vision_models()
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports", "calibration.json").write_text(json.dumps(calibration))


@pytest.fixture
def run_dir(tmp_path, cfg, monkeypatch):
    monkeypatch.chdir(tmp_path)
    run = tmp_path / "runs" / RUN
    pointbreaks = {
        "haiku": [_pointbreak(0.0), _pointbreak(1.0, status="no_frontier")],
        "luna": [_pointbreak(0.0), _pointbreak(1.0)],
    }
    _write_inputs(run, cfg, pointbreaks)
    return run


def _chunk_types(data: bytes) -> list[bytes]:
    types, pos = [], 8
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        types.append(data[pos + 4 : pos + 8])
        pos += 12 + length
    return types


@pytest.mark.parametrize(("make", "name"), FIGURES)
def test_figure_written_with_fixed_size(cfg, run_dir, make, name):
    path = make(cfg, run_dir)
    assert path == run_dir / "figures" / name
    assert path.stat().st_size > 0
    assert Image.open(path).size == SIZE


@pytest.mark.parametrize(("make", "name"), FIGURES)
def test_figure_is_repeatable(cfg, run_dir, make, name):
    first = make(cfg, run_dir).read_bytes()
    second = make(cfg, run_dir).read_bytes()
    assert first == second


@pytest.mark.parametrize(("make", "name"), FIGURES)
def test_figure_has_no_metadata_chunks(cfg, run_dir, make, name):
    data = make(cfg, run_dir).read_bytes()
    assert b"tEXt" not in _chunk_types(data)
    assert not {b"tEXt", b"zTXt", b"iTXt", b"tIME"} & set(_chunk_types(data))


def test_no_frontier_pointbreak_draws_same_as_absent(cfg, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with_entry = tmp_path / "with"
    without_entry = tmp_path / "without"
    _write_inputs(
        with_entry,
        cfg,
        {
            "haiku": [_pointbreak(0.0), _pointbreak(1.0, status="no_frontier")],
            "luna": [_pointbreak(0.0)],
        },
    )
    _write_inputs(
        without_entry,
        cfg,
        {"haiku": [_pointbreak(0.0)], "luna": [_pointbreak(0.0)]},
    )
    assert figures.accuracy_figure(cfg, with_entry).read_bytes() == (
        figures.accuracy_figure(cfg, without_entry).read_bytes()
    )


def test_missing_calls_raises(cfg, run_dir):
    (run_dir / "haiku" / "calls.parquet").unlink()
    with pytest.raises(FileNotFoundError):
        figures.accuracy_figure(cfg, run_dir)
    assert not (run_dir / "figures" / "accuracy.png").exists()


def test_reliability_survives_wilson_bound_below_accuracy(cfg, run_dir):
    path = Path("reports", "calibration.json")
    calibration = json.loads(path.read_text())
    for alias in calibration:
        calibration[alias]["bins"] = [
            {
                "lo": 0.75,
                "hi": 1.0,
                "n": 6,
                "mean_p": 0.9,
                "acc": 1.0,
                "wilson": [0.6, 0.9999999999999999],
            }
        ]
    path.write_text(json.dumps(calibration))
    assert figures.reliability_figure(cfg, run_dir).stat().st_size > 0
