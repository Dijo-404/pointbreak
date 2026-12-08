import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from pointbreak.config import load_config
from pointbreak.search import X_COLS, fit
from pointbreak.search.sim import simulate

TRUE = [0.5, -2.0, 1.0, -3.0]


@pytest.fixture(scope="module")
def cfg():
    loaded = load_config("config.yaml")
    loaded.params["n_pipes"] = replace(loaded.params["n_pipes"], high=48)
    return loaded


@pytest.fixture(scope="module")
def sim_frame(cfg):
    return simulate(TRUE, cfg.params, n_fit=2000, seed=1)


def _xy(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    rows = frame[frame["phase"] != "holdout"]
    return rows[list(X_COLS)].to_numpy(), rows["correct"].to_numpy(float)


def test_fit_logit_recovers_simulated_coefficients(sim_frame):
    fitted = fit.fit_logit(*_xy(sim_frame))
    assert fitted.coef.shape == (4,) and fitted.ci.shape == (4, 2)
    assert np.all(fitted.ci[:, 0] <= TRUE) and np.all(TRUE <= fitted.ci[:, 1])


def test_separated_data_gives_finite_result():
    x = np.linspace(0, 1, 40)[:, None]
    y = (x[:, 0] > 0.5).astype(float)
    for fitted in (fit.fit_logit(x, y), fit.fit_logit(np.c_[x, x[::-1]], y)):
        assert np.isfinite(fitted.coef).all() and np.isfinite(fitted.se).all()


def test_pointbreak_matches_hand_value_and_zero_denominator():
    coef = np.array([1.0, -2.0, 0.5, 1.0])
    assert fit.pointbreak(coef, 0, {1: 0.5, 2: 0.25}) == pytest.approx(0.75)
    assert fit.pointbreak(np.array([1.0, 0.0, 0.5, 1.0]), 0, {1: 0.5, 2: 0.25}) is None


def test_bootstrap_is_deterministic_for_a_seed(sim_frame):
    x, y = _xy(sim_frame)
    first = fit.bootstrap_fits(x, y, 20, seed=7)
    second = fit.bootstrap_fits(x, y, 20, seed=7)
    assert len(first) == 20
    for a, b in zip(first, second, strict=True):
        assert np.array_equal(a.coef, b.coef)


def test_bootstrap_falls_back_to_parametric_when_refits_fail(sim_frame, monkeypatch):
    x, y = _xy(sim_frame)
    monkeypatch.setattr(fit, "_wald", lambda x, y: None)
    fits = fit.bootstrap_fits(x, y, 10, seed=3)
    assert len(fits) == 10
    assert all(np.isfinite(f.coef).all() for f in fits)


def test_pointbreak_ci_is_none_without_enough_fits():
    assert fit.pointbreak_ci([], 0, {1: 0.5, 2: 0.0}) is None


def test_true_pointbreak_lies_inside_reported_ci(sim_frame, cfg):
    result = fit.fit_run(sim_frame, cfg)
    assert [p["status"] for p in result["pointbreaks"]] == ["ok", "out_of_range"]
    spec = cfg.params["crossing_rate"]
    cross = (cfg.search.stop_crossing - spec.low) / (spec.high - spec.low)
    for degradation, entry in zip((0.0, 1.0), result["pointbreaks"], strict=True):
        assert set(entry) == {"dial", "at", "x_star", "natural", "ci95", "natural_ci95", "status"}
        assert entry["at"] == {
            "crossing_rate": cfg.search.stop_crossing,
            "degradation": degradation,
        }
        true_x = fit.pointbreak(np.array(TRUE), 0, {1: cross, 2: degradation})
        lo, hi = entry["ci95"]
        assert lo <= true_x <= hi
        assert entry["natural"] == pytest.approx(8 + 40 * entry["x_star"])
        assert entry["natural_ci95"] == pytest.approx([8 + 40 * lo, 8 + 40 * hi])


def test_separated_calls_give_a_result(sim_frame, cfg):
    calls = sim_frame.copy()
    calls["correct"] = calls["x_pipes"] > 0.5
    result = fit.fit_run(calls, cfg)
    assert result["n"] == int((calls["phase"] != "holdout").sum())
    assert all(p["status"] in {"ok", "no_frontier"} for p in result["pointbreaks"])


def test_no_frontier_when_interval_includes_zero(sim_frame, cfg):
    calls = sim_frame.copy()
    rng = np.random.default_rng(0)
    calls["correct"] = rng.random(len(calls)) < 0.5
    result = fit.fit_run(calls, cfg)
    assert [p["status"] for p in result["pointbreaks"]] == ["no_frontier", "no_frontier"]
    for entry in result["pointbreaks"]:
        assert entry["x_star"] is None and entry["ci95"] is None
        assert entry["natural"] is None and entry["natural_ci95"] is None


def test_fit_dir_writes_fits_only_for_aliases_with_calls(sim_frame, cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(cfg.search, "bootstrap", 20)
    for alias in ("haiku", "codex"):
        folder = tmp_path / "run1" / alias
        folder.mkdir(parents=True)
        sim_frame.assign(model=alias).to_parquet(folder / "calls.parquet")
    fit.fit_dir(cfg, "run1", tmp_path)

    text = (tmp_path / "run1" / "haiku" / "fits.json").read_text()
    data = json.loads(text)
    assert set(data) == {"model", "n", "coef", "se", "ci95", "fit_path", "pointbreaks"}
    assert data["model"] == "haiku"
    assert text == json.dumps(data, indent=2, sort_keys=True) + "\n"
    assert not (tmp_path / "run1" / "luna" / "fits.json").exists()
    assert not (tmp_path / "run1" / "codex" / "fits.json").exists()


def test_fit_path_names_the_estimator_used(sim_frame, cfg):
    x, y = _xy(sim_frame)
    assert fit.fit_logit_path(x, y)[1] == "wald"
    assert fit.fit_run(sim_frame, cfg)["fit_path"] == "wald"
    sep_x = np.linspace(0, 1, 40)[:, None]
    fitted, path = fit.fit_logit_path(sep_x, (sep_x[:, 0] > 0.5).astype(float))
    assert path == "penalised" and np.isfinite(fitted.coef).all()
    assert np.array_equal(fitted.coef, fit.fit_logit(sep_x, (sep_x[:, 0] > 0.5).astype(float)).coef)


def test_fit_dir_rejects_calls_from_another_family(tmp_path):
    from pointbreak.config import load_config
    from pointbreak.search.fit import fit_dir

    cfg = load_config("config.yaml")
    folder = tmp_path / "main" / cfg.vision_models()[0]
    folder.mkdir(parents=True)
    pd.DataFrame({"family": ["circuit"], "phase": ["sobol"], "correct": [True]}).to_parquet(
        folder / "calls.parquet"
    )
    with pytest.raises(ValueError, match="config family"):
        fit_dir(cfg, "main", tmp_path)
