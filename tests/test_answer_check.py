import json
from pathlib import Path

import pytest

from pointbreak import families
from pointbreak.checks.answer import answer_check
from pointbreak.config import load_config

ROOT = Path(__file__).parents[1]


class FakeFamily:
    name = "fake"

    def answer(self, scene, question):
        return ["F1", "F3"]


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    return tmp_path


def write_task(folder: Path, task_id: str, scene: dict, answer: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    record = {"task_id": task_id, "question": "q", "answer": answer, "scene": scene}
    (folder / "task.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")


def test_passes_and_counts_twin_files(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "a", "a", scene, ["F1", "F3"])
    write_task(bench / "frontier" / "b", "b", scene, ["F1", "F3"])
    write_task(bench / "frontier" / "b" / "twin", "b-twin", scene, ["F1", "F3"])
    result = answer_check(cfg, bench)
    assert result == {"ok": True, "checked": 3, "mismatches": []}
    assert json.loads((in_tmp / "reports" / "answer_check.json").read_text()) == result


def test_mismatch_writes_report_and_raises(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "good", "good", scene, ["F1", "F3"])
    write_task(bench / "easy" / "bad", "bad", scene, ["F1"])
    with pytest.raises(RuntimeError, match="1 answer mismatches, first bad"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report == {"ok": False, "checked": 2, "mismatches": ["bad"]}


def test_unsorted_stored_answer_is_mismatch(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "a", "a", scene, ["F3", "F1"])
    with pytest.raises(RuntimeError, match="1 answer mismatches, first a"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report == {"ok": False, "checked": 1, "mismatches": ["a"]}
