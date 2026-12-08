import json
from dataclasses import replace

import numpy as np
import pytest

from pointbreak.config import load_config
from pointbreak.report import envelope
from pointbreak.report.tables import _envelope
from pointbreak.search import fit
from pointbreak.search.sim import simulate

TRUE = [1.0, -4.0, 0.0, -1.0]


@pytest.fixture(scope="module")
def cfg():
    loaded = load_config("config.yaml")
    return loaded.model_copy(update={"search": loaded.search.model_copy(update={"bootstrap": 60})})


@pytest.fixture(scope="module")
def frame():
    return simulate(TRUE, load_config("config.yaml").params, n_fit=600, n_holdout=24, seed=3)


def test_target_inverts_the_logistic():
    coef = np.array([1.0, -4.0, 0.5, -1.0])
    others = {1: 0.5, 2: 0.25}
    for target in (0.9, 0.75, 0.5, 0.1):
        x = fit.pointbreak(coef, 0, others, target)
        p = fit.predict(coef, np.array([[x, 0.5, 0.25]]))[0]
        assert p == pytest.approx(target)
    assert fit.pointbreak(coef, 0, others, 0.9) < fit.pointbreak(coef, 0, others, 0.5)


def test_target_half_equals_existing_pointbreak(frame, cfg):
    existing = fit.fit_run(frame, cfg)
    mine = envelope.model_envelope(frame, cfg)
    spec = cfg.params["n_pipes"]
    assert np.array_equal(mine["coef"], existing["coef"])
    for setting, pb in zip(mine["settings"], existing["pointbreaks"], strict=True):
        half = setting["targets"]["0.5"]
        assert half["x_star"] == pb["x_star"] and half["ci95"] == pb["ci95"]
        assert half["status"] == pb["status"]
        clipped = [min(max(v, spec.low), spec.high) for v in pb["natural_ci95"]]
        assert half["natural_ci95"] == pytest.approx(clipped)


def test_targets_are_ordered_and_bracketed_by_ci(frame, cfg):
    setting = envelope.model_envelope(frame, cfg)["settings"][0]
    t = setting["targets"]
    assert t["0.9"]["natural"] <= t["0.75"]["natural"] <= t["0.5"]["natural"]
    for entry in t.values():
        lo, hi = entry["natural_ci95"]
        assert lo <= entry["natural"] <= hi
        assert 8 <= lo and hi <= 80


def test_regions_and_classification():
    spec = replace(load_config("config.yaml").params["n_pipes"], low=8, high=80)
    targets = {
        "0.9": {"natural_ci95": [20.0, 40.0], "flags": {"lower": None}},
        "0.5": {"natural": 60.0},
    }
    setting = envelope.regions(targets, spec, trusted=True)
    assert setting["regions"] == {
        "high_reliability": [8, 20.0],
        "uncertain": [20.0, 60.0],
        "unreliable": [60.0, 80],
    }
    assert setting["escalation"] == {
        "automate": [8, 20.0],
        "review": [20.0, 60.0],
        "escalate": [60.0, 80],
    }
    assert [envelope.classify(n, setting) for n in (8, 20, 21, 60, 61)] == [
        "high_reliability",
        "high_reliability",
        "uncertain",
        "uncertain",
        "unreliable",
    ]
    clipped = {**targets, "0.9": {"natural_ci95": [8.0, 30.0], "flags": {"lower": "below_range"}}}
    below = envelope.regions(clipped, spec, trusted=True)
    assert below["automate_certified"] is False
    assert below["regions"]["high_reliability"] is None
    assert envelope.classify(8, below) == "uncertain"


def test_untrusted_fit_claims_no_automate_region():
    spec = replace(load_config("config.yaml").params["n_pipes"], low=8, high=80)
    targets = {
        "0.9": {"natural_ci95": [20.0, 40.0], "flags": {"lower": None}},
        "0.5": {"natural": 60.0},
    }
    setting = envelope.regions(targets, spec, trusted=False)
    assert setting["automate_certified"] is False
    assert setting["regions"]["high_reliability"] is None
    assert envelope.classify(10, setting) == "uncertain"


def test_out_of_range_bounds_are_clipped_and_flagged():
    spec = load_config("config.yaml").params["n_pipes"]
    assert envelope._clipped(spec, -0.2) == (8.0, "below_range")
    assert envelope._clipped(spec, 1.2) == (80.0, "above_range")
    assert envelope._clipped(spec, 0.5) == (44.0, None)


def test_no_frontier_has_no_regions(frame, cfg):
    flat = frame.copy()
    flat["correct"] = np.random.default_rng(0).random(len(flat)) < 0.5
    entry = envelope.model_envelope(flat, cfg)
    for setting in entry["settings"]:
        assert setting["regions"] is None
        assert envelope.classify(30, setting) is None
        assert all(t["status"] == "no_frontier" for t in setting["targets"].values())


def test_risk_coverage_on_holdout_only(frame, cfg):
    rc = envelope.model_envelope(frame, cfg)["risk_coverage"]
    assert rc["n"] == 24 and len(rc["curve"]) == 24
    assert [c["accepted"] for c in rc["curve"]] == list(range(1, 25))
    p = [c["min_p_hat"] for c in rc["curve"]]
    assert p == sorted(p, reverse=True)
    held = frame[frame["phase"] == "holdout"]
    assert rc["curve"][-1]["risk"] == pytest.approx(1 - held["correct"].mean())
    assert "n=24" in rc["note"] and "rough" in rc["note"]


def test_report_and_table(frame, cfg, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = tmp_path / "runs" / "r1" / "m1"
    folder.mkdir(parents=True)
    frame.to_parquet(folder / "calls.parquet")
    (folder / "fits.json").write_text(json.dumps(fit.fit_run(frame, cfg)))
    data = envelope.write_report(cfg, ["r1", "absent"], tmp_path / "runs", tmp_path / "out.json")
    assert "validated deployment policy" in data["disclaimer"]
    assert list(data["runs"]) == ["r1"]
    assert data["runs"]["r1"]["m1"]["matches_fits_json"] is True
    assert (tmp_path / "runs" / "r1" / "figures" / "envelope.png").stat().st_size > 0
    (tmp_path / "reports").mkdir()
    (tmp_path / "out.json").rename(tmp_path / "reports" / "reliability_envelope.json")
    table = _envelope(cfg, tmp_path / "runs" / "r1")
    assert table.count("| m1 |") == 2 and "p = 0.9" in table
