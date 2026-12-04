import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import chi2

from pointbreak.config import load_config
from pointbreak.search import X_COLS, interact
from pointbreak.search.sim import simulate

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
LINEAR = [0.5, -2.0, 1.0, -1.0]


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return load_config(CONFIG)


def save(frame: pd.DataFrame, alias: str) -> None:
    folder = Path("runs") / "main" / alias
    folder.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(folder / "calls.parquet")


def interacting(seed: int, rows: int = 4000) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    x = rng.random((rows, 3))
    z = 1.0 - 1.0 * x[:, 0] + 0.5 * x[:, 1] + 1.0 * x[:, 2] - 6.0 * x[:, 0] * x[:, 2]
    frame = pd.DataFrame(x, columns=X_COLS)
    frame["correct"] = rng.random(rows) < 1 / (1 + np.exp(-z))
    frame["phase"] = ["sobol"] * (rows - 100) + ["holdout"] * 100
    return frame


def loglik(x: np.ndarray, y: np.ndarray) -> float:
    fitted = interact.fit_logit(x, y)
    p = interact.predict(fitted.coef, x)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def test_linear_truth_keeps_the_term_out(cfg):
    for alias, seed in zip(cfg.vision_models(), (1, 2), strict=True):
        save(simulate(LINEAR, cfg.params, n_fit=1000, seed=seed), alias)
    result = interact.run(cfg, "main")
    assert set(result) == set(cfg.vision_models())
    for entry in result.values():
        assert set(entry) == {"lr_stat", "p_value", "keep"}
        assert entry["keep"] is False and entry["p_value"] > 0.05


def test_true_interaction_is_kept(cfg):
    for alias, seed in zip(cfg.vision_models(), (3, 4), strict=True):
        save(interacting(seed), alias)
    result = interact.run(cfg, "main")
    for entry in result.values():
        assert entry["keep"] is True and entry["p_value"] < 0.05


def test_statistic_matches_a_hand_computation_without_holdout_rows(cfg):
    frames = {a: interacting(s, rows=500) for a, s in zip(cfg.vision_models(), (5, 6))}
    for alias, frame in frames.items():
        frame.loc[frame["phase"] == "holdout", "correct"] = True
        save(frame, alias)
    result = interact.run(cfg, "main")
    for alias, frame in frames.items():
        rows = frame[frame["phase"] != "holdout"]
        x = rows[X_COLS].to_numpy()
        y = rows["correct"].to_numpy(float)
        stat = 2 * (loglik(np.column_stack([x, x[:, 0] * x[:, 2]]), y) - loglik(x, y))
        assert result[alias]["lr_stat"] == pytest.approx(stat)
        assert result[alias]["p_value"] == pytest.approx(chi2.sf(stat, df=1))


def test_report_is_deterministic(cfg):
    for alias in cfg.vision_models():
        save(interacting(7, rows=400), alias)
    result = interact.run(cfg, "main")
    first = Path("reports/interaction.json").read_text()
    interact.run(cfg, "main")
    assert Path("reports/interaction.json").read_text() == first
    assert first == json.dumps(result, indent=2, sort_keys=True) + "\n"


def test_missing_calls_name_the_alias_and_write_nothing(cfg):
    first, second = cfg.vision_models()
    save(interacting(8, rows=300), first)
    with pytest.raises(FileNotFoundError, match=second):
        interact.run(cfg, "main")
    assert not Path("reports/interaction.json").exists()


def test_perfectly_separated_calls_give_finite_numbers(cfg):
    for alias in cfg.vision_models():
        frame = interacting(9, rows=300)
        frame["correct"] = frame["x_pipes"] < 0.5
        save(frame, alias)
    for entry in interact.run(cfg, "main").values():
        assert np.isfinite(entry["lr_stat"]) and 0.0 <= entry["p_value"] <= 1.0
