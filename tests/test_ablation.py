import json
import threading
from pathlib import Path

import pytest

from pointbreak.ablation import run as mod
from pointbreak.config import load_config
from pointbreak.harness.types import CacheMiss, Mode, Result
from pointbreak.stats import wilson

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


def results(alias: str, correct: int, n: int) -> list[Result]:
    return [Result(f"t{i}", alias, i < correct, [], False, 0.0, "", True) for i in range(n)]


@pytest.fixture
def setup(tmp_path, monkeypatch):
    cfg = load_config(CONFIG)
    monkeypatch.chdir(tmp_path)
    tasks = [f"task{i}" for i in range(cfg.ablation.tasks)]
    seen = {"jobs": [], "loaded": []}
    score = {"vision": 15, "text": 27, "code": 30}

    def frontier_set(path, family, n):
        seen["loaded"].append((path, family.name, n))
        return tasks

    def record(arm, alias, got, mode):
        seen["jobs"].append((arm, alias, got, mode))
        return results(alias, score[arm], len(got))

    def make_evaluator(cfg, alias, mode):
        return lambda got: record("vision", alias, got, mode)

    monkeypatch.setattr(mod, "frontier_set", frontier_set)
    monkeypatch.setattr(mod, "make_evaluator", make_evaluator)
    monkeypatch.setattr(mod.text, "run_arm", lambda cfg, got, a, mode: record("text", a, got, mode))
    monkeypatch.setattr(
        mod.code,
        "run_arm",
        lambda cfg, got, mode: record("code", cfg.ablation.code_model, got, mode),
    )
    return cfg, tasks, seen


def test_report_shape_and_numbers(setup):
    cfg, tasks, seen = setup
    report = mod.run_ablation(cfg, "main", Mode.replay)
    assert seen["loaded"] == [(Path("benchmark/v1"), "pipenet", cfg.ablation.tasks)]
    assert set(report) == {"vision", "text", "code"}
    assert set(report["vision"]) == set(report["text"]) == set(cfg.vision_models())
    assert set(report["code"]) == {cfg.ablation.code_model}
    for arm, k in (("vision", 15), ("text", 27), ("code", 30)):
        for entry in report[arm].values():
            assert entry == {"n": 30, "accuracy": k / 30, "wilson": list(wilson(k, 30))}
    text = Path("reports/ablation.json").read_text()
    assert text == json.dumps(report, indent=2, sort_keys=True) + "\n"


def test_every_arm_gets_the_same_tasks_and_mode(setup):
    cfg, tasks, seen = setup
    mod.run_ablation(cfg, "main", Mode.record)
    assert len(seen["jobs"]) == 2 * len(cfg.vision_models()) + 1
    assert all(got is tasks and mode == Mode.record for _, _, got, mode in seen["jobs"])


def test_arms_run_in_parallel(setup, monkeypatch):
    cfg, *_ = setup
    barrier = threading.Barrier(2 * len(cfg.vision_models()) + 1, timeout=10)

    def wait(alias, got):
        barrier.wait()
        return results(alias, 0, len(got))

    monkeypatch.setattr(mod, "make_evaluator", lambda c, a, m: lambda got: wait(a, got))
    monkeypatch.setattr(mod.text, "run_arm", lambda c, got, a, m: wait(a, got))
    monkeypatch.setattr(mod.code, "run_arm", lambda c, got, m: wait("codex", got))
    mod.run_ablation(cfg, "main", Mode.replay)


def test_too_few_tasks_raise_before_any_arm(setup, monkeypatch):
    cfg, tasks, seen = setup
    monkeypatch.setattr(mod, "frontier_set", lambda *a: tasks[:-1])
    with pytest.raises(ValueError):
        mod.run_ablation(cfg, "main", Mode.replay)
    assert seen["jobs"] == []


def test_an_arm_error_propagates_and_writes_nothing(setup, monkeypatch):
    cfg, *_ = setup

    def miss(*args):
        raise CacheMiss("codex")

    monkeypatch.setattr(mod.code, "run_arm", miss)
    with pytest.raises(CacheMiss):
        mod.run_ablation(cfg, "main", Mode.replay)
    assert not Path("reports/ablation.json").exists()
