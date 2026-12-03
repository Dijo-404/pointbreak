import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from pointbreak.checks import blind
from pointbreak.config import load_config
from pointbreak.harness.types import Mode, Result
from pointbreak.search import acquire

ROOT = Path(__file__).parents[1]


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def fakes(monkeypatch):
    calls = {"built": [], "evaluator": []}

    def fake_build(family, x, index, seed):
        calls["built"].append((index, x, seed))
        return SimpleNamespace(task_id=f"t{index}")

    def fake_make(cfg, alias, mode, blind=False):
        calls["evaluator"].append((alias, mode, blind))

        def evaluate(tasks):
            return [
                Result(
                    task_id=t.task_id,
                    model=alias,
                    correct=i < calls["correct"],
                    parsed=None,
                    parse_fail=False,
                    jaccard=0.0,
                    response="",
                    cached=False,
                )
                for i, t in enumerate(tasks)
            ]

        return evaluate

    calls["correct"] = 0
    monkeypatch.setattr(blind.families, "load_family", lambda cfg: "family")
    monkeypatch.setattr(blind, "build_task", fake_build)
    monkeypatch.setattr(blind, "make_evaluator", fake_make)
    return calls


def test_three_of_thirty_is_not_flagged(cfg, workdir, fakes):
    fakes["correct"] = 3
    entry = blind.blind_baseline(cfg, "haiku", Mode.replay)
    assert entry == {"n": 30, "accuracy": 0.1, "flagged": False}


def test_four_of_thirty_is_flagged(cfg, workdir, fakes):
    fakes["correct"] = 4
    entry = blind.blind_baseline(cfg, "haiku", Mode.replay)
    assert entry["n"] == 30
    assert entry["accuracy"] == pytest.approx(4 / 30)
    assert entry["flagged"] is True


def test_builds_first_thirty_round0_tasks_blind(cfg, workdir, fakes):
    fakes["correct"] = 0
    blind.blind_baseline(cfg, "haiku", Mode.replay)
    points = acquire.initial_points(cfg.search.round0_points, cfg.global_seed)
    assert [index for index, _, _ in fakes["built"]] == list(range(30))
    assert fakes["built"][7][1] == tuple(float(v) for v in points[7])
    assert fakes["evaluator"] == [("haiku", Mode.replay, True)]


def test_merge_keeps_other_aliases(cfg, workdir, fakes):
    report = Path("reports") / "blind_baseline.json"
    report.parent.mkdir()
    report.write_text(json.dumps({"luna": {"n": 30, "accuracy": 0.2, "flagged": True}}))
    fakes["correct"] = 3
    blind.blind_baseline(cfg, "haiku", Mode.replay)
    merged = json.loads(report.read_text())
    assert set(merged) == {"haiku", "luna"}
    assert merged["luna"] == {"n": 30, "accuracy": 0.2, "flagged": True}
    assert report.read_text().endswith("\n")
