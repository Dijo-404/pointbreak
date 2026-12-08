import json
from dataclasses import replace

import pytest

from pointbreak.config import load_config
from pointbreak.search import fit
from pointbreak.search.sim import simulate


@pytest.fixture(scope="module")
def cfg():
    loaded = load_config("config.yaml")
    loaded.params["n_pipes"] = replace(loaded.params["n_pipes"], high=48)
    loaded.search.bootstrap = 100
    return loaded


@pytest.mark.parametrize(
    ("const", "status"),
    [(-1.0, "out_of_range"), (1.5, "ok"), (4.0, "out_of_range")],
)
def test_status_follows_the_tested_range(cfg, const, status):
    frame = simulate([const, -3.0, 0.0, 0.0], cfg.params, n_fit=2000, seed=5)
    entry = fit.fit_run(frame, cfg)["pointbreaks"][0]
    assert entry["status"] == status
    assert (0 <= entry["x_star"] <= 1) == (status == "ok")


@pytest.mark.parametrize(
    ("x_star", "status"),
    [(-1e-9, "out_of_range"), (0.0, "ok"), (1.0, "ok"), (1 + 1e-9, "out_of_range")],
)
def test_range_bounds_are_inclusive(cfg, monkeypatch, x_star, status):
    monkeypatch.setattr(fit, "pointbreak", lambda coef, dial, others, target=0.5: x_star)
    frame = simulate([1.5, -3.0, 0.0, 0.0], cfg.params, seed=5)
    entry = fit.fit_run(frame, cfg)["pointbreaks"][0]
    assert entry["status"] == status
    assert entry["x_star"] == x_star


def test_interval_crossing_a_bound_stays_ok(cfg):
    frame = simulate([0.3, -3.0, 0.0, 0.0], cfg.params, seed=5)
    entry = fit.fit_run(frame, cfg)["pointbreaks"][0]
    assert 0 <= entry["x_star"] <= 1
    assert entry["ci95"][0] < 0
    assert entry["status"] == "ok"


def test_reproduction_case_is_not_clipped(cfg, tmp_path):
    folder = tmp_path / "run" / "haiku"
    folder.mkdir(parents=True)
    simulate([1.2, -2.5, 0.8, -3.0], cfg.params, seed=7).to_parquet(folder / "calls.parquet")
    fit.fit_dir(cfg, "run", tmp_path)
    clean, degraded = json.loads((folder / "fits.json").read_text())["pointbreaks"]
    assert clean["status"] == "ok"
    assert degraded["status"] == "out_of_range"
    assert degraded["x_star"] < 0
    assert degraded["natural"] == pytest.approx(-17.49, abs=0.01)
    assert degraded["natural_ci95"][0] < degraded["natural"] < degraded["natural_ci95"][1]
