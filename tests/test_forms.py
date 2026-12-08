import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from pointbreak.report import forms
from pointbreak.search.sim import simulate

ROOT = Path(__file__).resolve().parents[1]
LINEAR = [0.5, -2.0, 1.0, -1.0]


def test_spline_is_zero_below_first_knot_and_linear_above_last():
    x = np.array([0.0, 0.05, 0.9, 0.95, 1.0])
    (h,) = forms._spline_cols(x)
    assert h[:2] == pytest.approx(0.0)
    second_difference = h[2] - 2 * h[3] + h[4]
    assert second_difference == pytest.approx(0.0, abs=1e-12)


def test_design_widths():
    x = np.random.default_rng(0).random((5, 3))
    assert forms.design("additive", x).shape == (5, 3)
    assert forms.design("interaction", x).shape == (5, 6)
    assert forms.design("spline", x).shape == (5, 6)


def test_overall_verdict_names_models_and_n():
    same = {"n_heldout": 64, "differs": []}
    assert "cannot tell the three forms apart" in forms.overall({"a": same, "b": same})
    assert "no model has held-out rows" in forms.overall({"c": {"n_heldout": 0, "differs": []}})
    apart = {"n_heldout": 64, "differs": ["spline"]}
    assert "Forms differ on held-out data for a (n=64)" in forms.overall({"a": apart})


def test_run_writes_report_with_consistent_verdict(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    shutil.copy(ROOT / "config.yaml", tmp_path / "config.yaml")
    frame = simulate(
        LINEAR, forms.load_config("config.yaml").params, n_fit=300, n_holdout=24, seed=5
    )
    folder = tmp_path / "runs" / "main" / "m1"
    folder.mkdir(parents=True)
    frame.to_parquet(folder / "calls.parquet")
    shared = simulate(
        LINEAR, forms.load_config("config.yaml").params, n_fit=48, n_holdout=0, seed=6
    )
    shared["phase"] = "shared"
    (tmp_path / "runs" / "shared_holdout" / "m1").mkdir(parents=True)
    shared.to_parquet(tmp_path / "runs" / "shared_holdout" / "m1" / "calls.parquet")

    report = forms.run(tmp_path / "runs")
    entry = report["models"]["m1"]
    assert entry["n_heldout"] == 72 and entry["n_train"] == 300
    assert set(entry["forms"]) == set(forms.FORMS)
    for form in entry["differs"]:
        lo, hi = entry["paired_brier_vs_additive"][form]["ci95"]
        assert lo > 0 or hi < 0
    if entry["differs"]:
        assert entry["verdict"].startswith(", ".join(entry["differs"]))
    else:
        assert entry["verdict"].startswith("cannot tell forms apart")
    assert (
        json.loads((tmp_path / "reports" / "model_forms.json").read_text())["verdict"]
        == report["verdict"]
    )



def test_holdout_rows_do_not_train_the_forms():
    params = forms.load_config("config.yaml").params
    frame = simulate(LINEAR, params, n_fit=200, n_holdout=24, seed=8)
    changed = frame.copy()
    changed["correct"] = changed["correct"].astype(int)
    held = changed["phase"] == "holdout"
    changed.loc[held, "correct"] = 1 - changed.loc[held, "correct"]
    before = forms.model_entry(frame, None, seed=0)
    after = forms.model_entry(changed, None, seed=0)
    for form in forms.FORMS:
        assert after["forms"][form]["in_sample_log_loss"] == pytest.approx(
            before["forms"][form]["in_sample_log_loss"]
        )
    assert after["n_heldout"] == before["n_heldout"] == 24
    assert before["heldout_sources"] == {"run_holdout": 24, "shared": 0}


def test_discover_follows_root(tmp_path):
    frame = simulate(LINEAR, forms.load_config("config.yaml").params, n_fit=60, n_holdout=0, seed=9)
    folder = tmp_path / "runs" / "main" / "m1"
    folder.mkdir(parents=True)
    frame.to_parquet(folder / "calls.parquet")
    assert forms.discover(tmp_path / "runs") == {"m1": "main"}
    assert forms.discover(tmp_path / "other") == {}
