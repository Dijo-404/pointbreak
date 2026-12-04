import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak import build, families
from pointbreak.config import load_config
from pointbreak.harness.types import Result
from pointbreak.search.pilot import EASY_X, HARD_X, run_pilot


class FakeFamily:
    name = "fake"
    system_prompt = ""

    def __init__(self, params):
        self.params = params

    def sample_scene(self, params, rng: np.random.Generator):
        rng.random()
        return {"valves": []}

    def make_question(self, scene, rng):
        return "q"

    def answer(self, scene, question):
        return []

    def render(self, scene, params, rng):
        return Image.new("RGB", (4, 4))

    def validate(self, task):
        return []


def fake_evaluator(easy_ok: bool, hard_ok: bool):
    calls = []

    def evaluate(tasks):
        calls.append(len(tasks))
        out = []
        for t in tasks:
            n = t.params["n_pipes"]
            correct = (n == 8 and easy_ok) or (n == 48 and hard_ok)
            out.append(
                Result(
                    task_id=t.task_id,
                    model="fake",
                    correct=correct,
                    parsed=[],
                    parse_fail=False,
                    jaccard=0.0,
                    response="",
                    cached=False,
                )
            )
        return out

    return evaluate, calls


CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.yaml"


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    config = load_config(CONFIG_PATH)
    config.params["n_pipes"] = replace(config.params["n_pipes"], high=48)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(families, "load_family", lambda c: FakeFamily(c.params))
    return config


def report_of(tmp_path):
    return json.loads((tmp_path / "reports" / "pilot.json").read_text())


def test_accurate_corners_are_not_flat(cfg, tmp_path):
    evaluate, calls = fake_evaluator(easy_ok=True, hard_ok=False)
    out = run_pilot(cfg, "haiku", evaluate)
    assert calls == [10]
    assert out["flat"] is False
    assert out["widen"] == []
    assert out["easy"] == {"n": 5, "accuracy": 1.0}
    assert out["hard"] == {"n": 5, "accuracy": 0.0}
    assert report_of(tmp_path)["haiku"] == {
        "easy": {"n": 5, "accuracy": 1.0},
        "hard": {"n": 5, "accuracy": 0.0},
        "flat": False,
    }


def test_low_easy_accuracy_widens_easy_end(cfg):
    evaluate, _ = fake_evaluator(easy_ok=False, hard_ok=False)
    out = run_pilot(cfg, "haiku", evaluate)
    assert out["flat"] is True
    assert len(out["widen"]) == 1
    assert "Easy corner" in out["widen"][0]
    assert "lower" in out["widen"][0].lower()


def test_high_hard_accuracy_hints_n_pipes_up_to_80(cfg):
    evaluate, _ = fake_evaluator(easy_ok=True, hard_ok=True)
    out = run_pilot(cfg, "haiku", evaluate)
    assert out["flat"] is True
    assert len(out["widen"]) == 1
    assert "Hard corner" in out["widen"][0]
    assert "n_pipes" in out["widen"][0] and "80" in out["widen"][0]


def test_two_aliases_both_survive(cfg, tmp_path):
    run_pilot(cfg, "haiku", fake_evaluator(easy_ok=True, hard_ok=False)[0])
    run_pilot(cfg, "claude", fake_evaluator(easy_ok=False, hard_ok=False)[0])
    report = report_of(tmp_path)
    assert set(report) == {"haiku", "claude"}
    assert report["haiku"]["flat"] is False
    assert report["claude"]["flat"] is True
    assert set(report["claude"]) == {"easy", "hard", "flat"}


@pytest.fixture
def built(monkeypatch):
    seen = []
    real = build.build_task

    def spy(family, x, index, seed):
        seen.append((x, index))
        return real(family, x, index, seed)

    monkeypatch.setattr(build, "build_task", spy)
    return seen


def test_corners_use_pilot_indices(cfg, built):
    run_pilot(cfg, "haiku", fake_evaluator(easy_ok=True, hard_ok=False)[0])
    assert built == [(EASY_X, i) for i in range(2000, 2005)] + [
        (HARD_X, i) for i in range(2005, 2010)
    ]


def test_hard_indices_start_at_2005_for_fewer_tasks(cfg, built):
    cfg.pilot.tasks_per_corner = 3
    run_pilot(cfg, "haiku", fake_evaluator(easy_ok=True, hard_ok=False)[0])
    assert built == [(EASY_X, i) for i in range(2000, 2003)] + [
        (HARD_X, i) for i in range(2005, 2008)
    ]


def test_one_summary_line_per_corner(cfg, capsys):
    run_pilot(cfg, "haiku", fake_evaluator(easy_ok=True, hard_ok=False)[0])
    lines = capsys.readouterr().out.splitlines()
    assert lines == [
        "haiku easy n=5 accuracy=1.00",
        "haiku hard n=5 accuracy=0.00",
    ]
