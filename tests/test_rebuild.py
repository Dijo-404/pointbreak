import itertools
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak import families
from pointbreak.checks import blind as blind_module
from pointbreak.checks import calibration as calibration_module
from pointbreak.checks.rebuild import rebuild_check, rebuild_points
from pointbreak.checks.run import run_all
from pointbreak.checks.solver import reference
from pointbreak.config import load_config
from pointbreak.families.base import ParamSpec
from pointbreak.harness.types import Mode
from pointbreak.search import acquire

ROOT = Path(__file__).parents[1]
POINTS = np.array([[0.1], [0.5], [0.9]])


class FakeFamily:
    name = "fake"
    params = {"x": ParamSpec(0.0, 1.0, "float")}
    system_prompt = ""

    def __init__(self, render_source=None, messages=(), answer_value=("A", "B")):
        self.render_source = render_source
        self.messages = list(messages)
        self.answer_value = list(answer_value)

    def sample_scene(self, params, rng):
        return {"v": int(rng.integers(0, 256))}

    def make_question(self, scene, rng):
        return "q"

    def answer(self, scene, question):
        return self.answer_value

    def render(self, scene, params, rng):
        value = int(rng.integers(0, 256))
        if self.render_source is not None:
            value = next(self.render_source)
        return Image.new("RGB", (8, 8), (value, value, value))

    def validate(self, task):
        return list(self.messages)


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def fake_points(monkeypatch):
    monkeypatch.setattr(acquire, "initial_points", lambda n, seed: POINTS[:n])


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def fake_checks(monkeypatch):
    calls = {"blind": [], "calibration": []}

    def blind(cfg, alias, mode):
        calls["blind"].append((alias, mode))
        return {"n": 30, "accuracy": 0.0, "flagged": False}

    def calibration(cfg, run):
        calls["calibration"].append(run)
        return {"n": 24, "brier": 0.1, "bins": []}

    monkeypatch.setattr(blind_module, "blind_baseline", blind)
    monkeypatch.setattr(calibration_module, "calibration", calibration)
    return calls


def test_rebuild_check_passes_for_deterministic_family(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    result = rebuild_check(cfg, 3)
    assert result["ok"] is True
    assert result["n"] == 3
    assert [t["match"] for t in result["tasks"]] == [True, True, True]
    assert all(len(t["image_sha256"]) == 64 for t in result["tasks"])


def test_rebuild_check_writes_report(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    returned = rebuild_check(cfg, 2)
    text = (in_tmp / "reports" / "rebuild_check.json").read_text()
    assert json.loads(text) == returned
    assert text == json.dumps(returned, indent=2, sort_keys=True) + "\n"


def test_rebuild_check_fails_when_builds_differ(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(
        families, "load_family", lambda cfg: FakeFamily(render_source=itertools.count())
    )
    result = rebuild_check(cfg, 2)
    assert result["ok"] is False
    assert [t["match"] for t in result["tasks"]] == [False, False]
    assert json.loads((in_tmp / "reports" / "rebuild_check.json").read_text())["ok"] is False


def test_rebuild_points_use_index_range_and_seed(cfg, monkeypatch):
    seen = []

    def fake_points(n, seed):
        seen.append((n, seed))
        return POINTS[:n]

    monkeypatch.setattr(acquire, "initial_points", fake_points)
    points = rebuild_points(cfg, 3)
    assert seen == [(3, cfg.global_seed)]
    assert [index for index, _ in points] == [5000, 5001, 5002]


def test_run_all_summary_and_skips_missing_inputs(
    cfg, fake_points, in_tmp, monkeypatch, fake_checks
):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    summary = run_all(cfg, "main", Mode.replay)
    assert set(summary) == {
        "ok",
        "failed",
        "rebuild",
        "answer",
        "blind",
        "calibration",
        "validate",
        "skipped",
    }
    assert summary["ok"] is False
    assert summary["failed"] == ["answer", "independent"]
    assert summary["rebuild"]["ok"] is True
    assert summary["answer"] is None
    assert summary["calibration"] is None
    assert summary["validate"] == {}
    assert summary["skipped"] == ["answer", "calibration"]
    assert set(summary["blind"]) == set(cfg.vision_models())
    assert fake_checks["blind"] == [("haiku", Mode.replay), ("luna", Mode.replay)]
    assert fake_checks["calibration"] == []


def test_run_all_runs_answer_and_calibration_when_inputs_exist(
    cfg, fake_points, in_tmp, monkeypatch, fake_checks, load_scene
):
    scene = load_scene("scene_basic")
    answer = reference(scene)
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily(answer_value=answer))
    task_dir = in_tmp / "benchmark" / cfg.emit.version / "easy" / "t"
    task_dir.mkdir(parents=True)
    record = {"task_id": "t", "question": "q", "answer": answer, "scene": scene}
    (task_dir / "task.json").write_text(json.dumps(record))
    (in_tmp / "runs" / "main").mkdir(parents=True)
    summary = run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is True
    assert summary["failed"] == []
    assert summary["answer"]["independent"] == {"checked": 1, "mismatches": [], "ok": True}
    assert summary["calibration"]["brier"] == 0.1
    assert summary["skipped"] == []
    assert fake_checks["calibration"] == ["main"]


def test_run_all_fails_answer_stage_on_mismatch(
    cfg, fake_points, in_tmp, monkeypatch, fake_checks
):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    task_dir = in_tmp / "benchmark" / cfg.emit.version / "easy" / "t"
    task_dir.mkdir(parents=True)
    record = {"task_id": "t", "question": "q", "answer": ["A"], "scene": {}}
    (task_dir / "task.json").write_text(json.dumps(record))
    summary = run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["answer", "independent"]
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report["ok"] is False


def test_run_all_logs_validate_messages(cfg, fake_points, in_tmp, monkeypatch, fake_checks):
    monkeypatch.setattr(
        families, "load_family", lambda cfg: FakeFamily(messages=["label too small"])
    )
    summary = run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert "validate" in summary["failed"]
    assert len(summary["validate"]) == len(POINTS)
    assert all(v == ["label too small"] for v in summary["validate"].values())
    lines = (in_tmp / "reports" / "rejections.jsonl").read_text().splitlines()
    assert {json.loads(line)["kind"] for line in lines} == {"validate"}


def test_run_all_not_ok_when_rebuild_differs(cfg, fake_points, in_tmp, monkeypatch, fake_checks):
    monkeypatch.setattr(
        families, "load_family", lambda cfg: FakeFamily(render_source=itertools.count())
    )
    summary = run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["rebuild"]["ok"] is False
