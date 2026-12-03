from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from pointbreak import families
from pointbreak.config import load_config
from pointbreak.harness.types import Result
from pointbreak.search import acquire, fit
from pointbreak.search.loop import COLUMNS, run_search

CONFIG = Path(__file__).parents[1] / "config.yaml"


class FakeFamily:
    name = "fake"
    system_prompt = ""

    def __init__(self, params):
        self.params = params

    def sample_scene(self, params, rng):
        return {"valves": []}

    def make_question(self, scene, rng):
        return "q"

    def answer(self, scene, question):
        return []

    def render(self, scene, params, rng):
        return Image.new("RGB", (1, 1))


def fake_points(n, seed):
    return np.random.default_rng(seed).random((n, 3))


def fake_next(boot_coefs, k, min_dist, seed, candidates=4096, lam=1.0):
    return np.random.default_rng(seed).random((k, 3))


def fake_bootstrap(x, y, n, seed):
    return [fit.Fit(coef=np.zeros(4), se=np.zeros(4), ci=np.zeros((4, 2)), n=len(y))]


def no_interval(boots, dial, others):
    return None


def sim_correct(task):
    x = (task.params["n_pipes"] - 8) / 40
    p = 1 / (1 + np.exp(-(2 - 4 * x - 2 * task.params["degradation"])))
    return bool(np.random.default_rng(task.seed).random() < p)


def evaluator(seen):
    def evaluate(tasks):
        seen.append([t.task_id for t in tasks])
        out = []
        for t in tasks:
            correct = sim_correct(t)
            out.append(
                Result(
                    task_id=t.task_id,
                    model="fake",
                    correct=correct,
                    parsed=["a"] if correct else None,
                    parse_fail=False,
                    jaccard=float(correct),
                    response="",
                    cached=False,
                )
            )
        return out

    return evaluate


@pytest.fixture
def cfg(monkeypatch):
    config = load_config(CONFIG)
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily(cfg.params))
    monkeypatch.setattr(acquire, "initial_points", fake_points)
    monkeypatch.setattr(acquire, "holdout_points", fake_points)
    monkeypatch.setattr(acquire, "next_batch", fake_next)
    monkeypatch.setattr(fit, "bootstrap_fits", fake_bootstrap)
    monkeypatch.setattr(fit, "pointbreak_ci", no_interval)
    return config


def test_writes_every_round(cfg, tmp_path):
    seen = []
    path = run_search(cfg, "fake", "main", evaluator(seen), root=tmp_path)
    frame = pd.read_parquet(path)

    assert list(frame.columns) == COLUMNS
    assert len(frame) == 48 + 4 * 24 + 24
    assert frame["index"].tolist() == list(range(144)) + list(range(1000, 1024))
    phases = frame.groupby(["phase", "round"]).size().to_dict()
    assert phases == {
        ("adaptive", 1): 24,
        ("adaptive", 2): 24,
        ("adaptive", 3): 24,
        ("adaptive", 4): 24,
        ("holdout", 0): 24,
        ("sobol", 0): 48,
    }
    assert (frame["model"] == "fake").all()
    assert frame["parsed"].isna().sum() == (~frame["correct"]).sum()


def test_rewrites_file_after_each_round(cfg, tmp_path):
    sizes = []

    def evaluate(tasks):
        path = tmp_path / "main" / "fake" / "calls.parquet"
        sizes.append(len(pd.read_parquet(path)) if path.exists() else 0)
        return evaluator([])(tasks)

    run_search(cfg, "fake", "main", evaluate, root=tmp_path)
    assert sizes == [0, 48, 72, 96, 120, 144]


def test_resume_after_crash_skips_finished_rounds(cfg, tmp_path):
    first_seen = []
    calls = {"n": 0}
    crash_evaluate = evaluator(first_seen)

    def crashing(tasks):
        calls["n"] += 1
        if calls["n"] == 4:
            raise RuntimeError("simulated crash")
        return crash_evaluate(tasks)

    with pytest.raises(RuntimeError, match="simulated crash"):
        run_search(cfg, "fake", "main", crashing, root=tmp_path)

    done = pd.read_parquet(tmp_path / "main" / "fake" / "calls.parquet")
    assert len(done) == 48 + 24 + 24

    resume_seen = []
    path = run_search(cfg, "fake", "main", evaluator(resume_seen), root=tmp_path)
    frame = pd.read_parquet(path)

    evaluated = [task_id for batch in resume_seen for task_id in batch]
    assert len(evaluated) == 24 + 24 + 24
    assert set(evaluated).isdisjoint(done["task_id"])
    assert len(frame) == 168
    assert frame["task_id"].is_unique


def test_narrow_interval_stops_early_and_runs_holdout(cfg, tmp_path, monkeypatch):
    others_seen = []

    def narrow(boots, dial, others):
        others_seen.append((dial, dict(others)))
        return (0.4, 0.45)

    monkeypatch.setattr(fit, "pointbreak_ci", narrow)
    seen = []
    path = run_search(cfg, "fake", "main", evaluator(seen), root=tmp_path)
    frame = pd.read_parquet(path)

    assert set(frame["round"][frame["phase"] == "adaptive"]) == {1}
    assert (frame[frame["phase"] == "holdout"]).shape[0] == 24
    assert len(frame) == 48 + 24 + 24
    assert {dial for dial, _ in others_seen} == {0}
    assert {others[1] for _, others in others_seen} == {0.5}
    assert {others[2] for _, others in others_seen} == {0.0, 1.0}


def test_wide_interval_at_one_degradation_keeps_going(cfg, tmp_path, monkeypatch):
    def narrow_at_zero(boots, dial, others):
        return (0.4, 0.45) if others[2] == 0.0 else (0.1, 0.9)

    monkeypatch.setattr(fit, "pointbreak_ci", narrow_at_zero)
    path = run_search(cfg, "fake", "main", evaluator([]), root=tmp_path)
    assert len(pd.read_parquet(path)) == 168


def test_same_seeds_same_frame(cfg, tmp_path):
    first = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path / "a"))
    second = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path / "b"))
    pd.testing.assert_frame_equal(first, second)
