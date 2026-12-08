import json
from pathlib import Path

import pytest

from pointbreak import families
from pointbreak.checks.answer import answer_check
from pointbreak.checks.solver import reference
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
    assert result == {
        "ok": True,
        "checked": 3,
        "mismatches": [],
        "independent": {"checked": 3, "mismatches": [], "ok": True},
    }
    assert json.loads((in_tmp / "reports" / "answer_check.json").read_text()) == result


def test_mismatch_writes_report_and_raises(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "good", "good", scene, ["F1", "F3"])
    write_task(bench / "easy" / "bad", "bad", scene, ["F1"])
    with pytest.raises(RuntimeError, match="1 answer mismatches, first bad"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report["ok"] is False
    assert report["mismatches"] == ["bad"]
    assert report["independent"] == {"checked": 2, "mismatches": ["bad"], "ok": False}


def test_unsorted_stored_answer_is_mismatch(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "a", "a", scene, ["F3", "F1"])
    with pytest.raises(RuntimeError, match="1 answer mismatches, first a"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report["mismatches"] == ["a"]


def test_independent_solver_catches_an_answer_the_family_also_gets_wrong(
    cfg, in_tmp, load_scene, monkeypatch
):
    scene = load_scene("scene_basic")
    wrong = [label for label in sorted(scene["fixtures"]) if label not in reference(scene)]
    monkeypatch.setattr(FakeFamily, "answer", lambda self, scene, question: wrong)
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "same", "same", scene, wrong)
    with pytest.raises(RuntimeError, match="1 answer mismatches, first same"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report["mismatches"] == []
    assert report["independent"] == {"checked": 1, "mismatches": ["same"], "ok": False}
    assert report["ok"] is False


def test_malformed_scene_is_an_independent_mismatch(cfg, in_tmp):
    bench = in_tmp / "benchmark" / "v1"
    write_task(bench / "easy" / "a", "a", {}, ["F1", "F3"])
    with pytest.raises(RuntimeError, match="first a"):
        answer_check(cfg, bench)
    report = json.loads((in_tmp / "reports" / "answer_check.json").read_text())
    assert report["independent"] == {"checked": 1, "mismatches": ["a"], "ok": False}


def test_stored_benchmark_matches_the_independent_solver():
    tasks = sorted((ROOT / "benchmark" / "v1").glob("**/task.json"))
    if not tasks:
        pytest.skip("no benchmark")
    for path in tasks:
        record = json.loads(path.read_text())
        assert reference(record["scene"]) == record["answer"], record["task_id"]
