import json
from pathlib import Path

import numpy as np
import pytest

from pointbreak.checks import calibration
from pointbreak.config import load_config
from pointbreak.search.sim import simulate

ROOT = Path(__file__).parents[1]
COEF = [0.3, 1.0, -0.5, -1.0]


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write_run(cfg, alias, run="main", holdout=True):
    frame = simulate(COEF, cfg.params, model=alias, seed=3)
    if not holdout:
        frame["phase"] = "adaptive"
    base = Path("runs") / run / alias
    base.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(base / "calls.parquet")
    (base / "fits.json").write_text(json.dumps({"model": alias, "n": 144, "coef": COEF}))


def test_holdout_only_and_bins_cover_rows(cfg, workdir):
    write_run(cfg, "haiku")
    write_run(cfg, "luna")
    report = calibration.calibration(cfg, "main")
    entry = report["haiku"]
    assert entry["n"] == 24
    assert 0.0 <= entry["brier"] <= 1.0
    assert sum(b["n"] for b in entry["bins"]) == 24
    assert len(entry["bins"]) == 4


def test_merge_keeps_other_aliases(cfg, workdir):
    write_run(cfg, "haiku")
    write_run(cfg, "luna")
    report = Path("reports") / "calibration.json"
    report.parent.mkdir()
    report.write_text(json.dumps({"other": {"n": 1, "brier": 0.0, "bins": []}}))
    calibration.calibration(cfg, "main")
    merged = json.loads(report.read_text())
    assert set(merged) == {"other", "haiku", "luna"}
    assert merged["other"] == {"n": 1, "brier": 0.0, "bins": []}


def test_empty_holdout_raises(cfg, workdir):
    write_run(cfg, "haiku", holdout=False)
    write_run(cfg, "luna")
    with pytest.raises(ValueError, match="haiku"):
        calibration.calibration(cfg, "main")


def test_prediction_uses_fitted_coef(cfg, workdir):
    write_run(cfg, "haiku")
    write_run(cfg, "luna")
    entry = calibration.calibration(cfg, "main")["haiku"]
    frame = simulate(COEF, cfg.params, model="haiku", seed=3)
    x = frame.loc[frame["phase"] == "holdout", ["x_pipes", "x_cross", "x_degr"]].to_numpy()
    p = 1 / (1 + np.exp(-(COEF[0] + x @ np.array(COEF[1:]))))
    y = frame.loc[frame["phase"] == "holdout", "correct"].astype(int).to_numpy()
    assert entry["brier"] == pytest.approx(float(np.mean((p - y) ** 2)))
