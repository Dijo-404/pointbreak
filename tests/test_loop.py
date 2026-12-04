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
def log():
    return {"initial": [], "holdout": [], "next": [], "bootstrap": []}


@pytest.fixture
def cfg(monkeypatch, log):
    config = load_config(CONFIG)

    def initial(n, seed):
        log["initial"].append((n, seed))
        return fake_points(n, seed)

    def holdout(n, seed):
        log["holdout"].append((n, seed))
        return fake_points(n, seed)

    def next_batch(boot_coefs, k, min_dist, seed, candidates=4096, lam=1.0):
        log["next"].append((boot_coefs.shape, k, min_dist, seed, candidates, lam))
        return np.random.default_rng(seed).random((k, 3))

    def bootstrap(x, y, n, seed):
        log["bootstrap"].append((n, seed, len(y)))
        coef = np.full(4, float(seed))
        return [fit.Fit(coef=coef, se=np.zeros(4), ci=np.zeros((4, 2)), n=len(y))] * 2

    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily(cfg.params))
    monkeypatch.setattr(acquire, "initial_points", initial)
    monkeypatch.setattr(acquire, "holdout_points", holdout)
    monkeypatch.setattr(acquire, "next_batch", next_batch)
    monkeypatch.setattr(fit, "bootstrap_fits", bootstrap)
    monkeypatch.setattr(fit, "pointbreak_ci", no_interval)
    return config


def test_writes_every_round(cfg, tmp_path):
    seen = []
    path = run_search(cfg, "fake", "main", evaluator(seen), root=tmp_path)
    frame = pd.read_parquet(path)

    assert list(frame.columns) == COLUMNS
    assert [p.name for p in path.parent.iterdir()] == ["calls.parquet"]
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


def test_unbuildable_scene_is_retried_with_another_seed(cfg, tmp_path, monkeypatch):
    original = FakeFamily.sample_scene

    def flaky(self, params, rng):
        if rng.bit_generator.state["state"]["state"] % 7 == 0:
            raise RuntimeError("no non-trivial scene")
        return original(self, params, rng)

    monkeypatch.setattr(FakeFamily, "sample_scene", flaky)
    frame = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path))

    assert len(frame) == 48 + 4 * 24 + 24
    assert (frame["index"] >= 10_000).any()
    assert frame["task_id"].is_unique


def test_passes_contract_seeds_and_counts(cfg, tmp_path, log):
    run_search(cfg, "fake", "main", evaluator([]), root=tmp_path)
    s = cfg.global_seed
    search = cfg.search

    assert log["initial"] == [(48, s)]
    assert log["holdout"] == [(24, s + 1000)]
    assert log["next"] == [
        ((2, 4), 24, search.min_dist, s + r, search.candidates, search.lambda_) for r in range(1, 5)
    ]
    assert log["bootstrap"] == [
        call
        for r in range(1, 5)
        for call in ((200, s + r, 24 + 24 * r), (1000, s + r, 48 + 24 * r))
    ]


def test_rewrites_file_after_each_round(cfg, tmp_path):
    sizes = []

    def evaluate(tasks):
        path = tmp_path / "main" / "fake" / "calls.parquet"
        sizes.append(len(pd.read_parquet(path)) if path.exists() else 0)
        return evaluator([])(tasks)

    run_search(cfg, "fake", "main", evaluate, root=tmp_path)
    assert sizes == [0, 48, 72, 96, 120, 144]


def test_resume_after_crash_skips_finished_rounds(cfg, tmp_path):
    whole = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path / "whole"))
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
    pd.testing.assert_frame_equal(frame, whole)


def narrow_for(seed_offset, min_rows):
    def interval(boots, dial, others):
        seed, rows = boots[0].coef[0], boots[0].n
        return (0.4, 0.45) if seed == SEED + seed_offset and rows >= min_rows else None

    return interval


SEED = load_config(CONFIG).global_seed


@pytest.mark.parametrize(
    ("seed_offset", "crash_call", "rounds"),
    [(1, 4, [1, 2, 3, 4]), (2, 4, [1, 2])],
)
def test_resume_stops_at_same_round(cfg, tmp_path, monkeypatch, seed_offset, crash_call, rounds):
    monkeypatch.setattr(fit, "pointbreak_ci", narrow_for(seed_offset, 96))
    whole = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path / "whole"))
    assert sorted(set(whole["round"][whole["phase"] == "adaptive"])) == rounds

    calls = {"n": 0}

    def crashing(tasks):
        calls["n"] += 1
        if calls["n"] == crash_call:
            raise RuntimeError("simulated crash")
        return evaluator([])(tasks)

    with pytest.raises(RuntimeError, match="simulated crash"):
        run_search(cfg, "fake", "main", crashing, root=tmp_path)
    resumed = pd.read_parquet(run_search(cfg, "fake", "main", evaluator([]), root=tmp_path))
    pd.testing.assert_frame_equal(resumed, whole)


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
