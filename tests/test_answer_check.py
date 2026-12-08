import json
import sys
from pathlib import Path

import pytest

from pointbreak import families
from pointbreak.checks import solver
from pointbreak.checks.answer import answer_check
from pointbreak.checks.solver import agrees, reference
from pointbreak.config import load_config

ROOT = Path(__file__).parents[1]
EXTRA = ROOT / "benchmark" / "v1-extra"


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


def report(in_tmp: Path) -> dict:
    return json.loads((in_tmp / "reports" / "answer_check.json").read_text())


def test_passes_and_counts_twin_files(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark"
    write_task(bench / "v1" / "easy" / "a", "a", scene, ["F1", "F3"])
    write_task(bench / "v1" / "frontier" / "b", "b", scene, ["F1", "F3"])
    write_task(bench / "v1" / "frontier" / "b" / "twin", "b-twin", scene, ["F1", "F3"])
    result = answer_check(cfg, bench)
    assert result["ok"] is True
    assert result["checked"] == 3
    assert result["mismatches"] == []
    assert result["independent"] == {"checked": 3, "mismatches": [], "ok": True}
    assert report(in_tmp) == result


def test_mismatch_returns_not_raises(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark"
    write_task(bench / "v1" / "easy" / "good", "good", scene, ["F1", "F3"])
    write_task(bench / "v1" / "easy" / "bad", "bad", scene, ["F1"])
    result = answer_check(cfg, bench)
    assert result["ok"] is False
    assert result["mismatches"] == ["bad"]
    assert result["independent"] == {"checked": 2, "mismatches": ["bad"], "ok": False}
    assert report(in_tmp) == result


def test_unsorted_stored_answer_is_mismatch(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    write_task(in_tmp / "benchmark" / "v1" / "easy" / "a", "a", scene, ["F3", "F1"])
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["mismatches"] == ["a"]
    assert result["ok"] is False


def test_family_only_error_does_not_blame_the_solver(cfg, in_tmp, load_scene, monkeypatch):
    scene = load_scene("scene_basic")
    monkeypatch.setattr(FakeFamily, "answer", lambda self, scene, question: ["F1"])
    write_task(in_tmp / "benchmark" / "v1" / "easy" / "a", "a", scene, reference(scene))
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["mismatches"] == ["a"]
    assert result["independent"] == {"checked": 1, "mismatches": [], "ok": True}


def test_independent_solver_catches_an_answer_the_family_also_gets_wrong(
    cfg, in_tmp, load_scene, monkeypatch
):
    scene = load_scene("scene_basic")
    wrong = [label for label in sorted(scene["fixtures"]) if label not in reference(scene)]
    monkeypatch.setattr(FakeFamily, "answer", lambda self, scene, question: wrong)
    write_task(in_tmp / "benchmark" / "v1" / "easy" / "same", "same", scene, wrong)
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["mismatches"] == []
    assert result["independent"] == {"checked": 1, "mismatches": ["same"], "ok": False}
    assert result["ok"] is False


def test_malformed_scene_is_an_independent_mismatch(cfg, in_tmp):
    write_task(in_tmp / "benchmark" / "v1" / "easy" / "a", "a", {}, ["F1", "F3"])
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["independent"] == {"checked": 1, "mismatches": ["a"], "ok": False}


def test_three_element_edge_is_an_independent_mismatch(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    scene["edges"][0] = [*scene["edges"][0], "n9"]
    write_task(in_tmp / "benchmark" / "v1" / "easy" / "a", "a", scene, ["F1", "F3"])
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["independent"]["mismatches"] == ["a"]
    assert result["ok"] is False


def test_other_versions_are_checked_and_fail_the_run(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    bench = in_tmp / "benchmark"
    write_task(bench / "v1" / "easy" / "a", "a", scene, ["F1", "F3"])
    write_task(bench / "v1.1" / "easy" / "b", "b", scene, ["F1"])
    result = answer_check(cfg, bench)
    assert result["ok"] is False
    assert result["mismatches"] == []
    assert set(result["versions"]) == {"v1", "v1.1"}
    assert result["versions"]["v1.1"]["mismatches"] == ["b"]


def test_pressure_record_is_partial_and_checks_reachability(in_tmp, load_scene):
    scene = load_scene("scene_basic")
    question = (
        "Water enters at SOURCE at fixed pressure and every fixture draws the same flow. "
        "Closed valves block flow. Treat every pipe as identical. Only fixtures that receive "
        "water count. Which fixture has the lowest pressure? ANSWER"
    )
    record = {"scene": scene, "question": question, "answer": ["F1"]}
    assert agrees(record) == (True, False)
    assert agrees({**record, "answer": []}) == (False, False)
    assert agrees({**record, "answer": ["NOPE"]}) == (False, False)


def test_leak_record_uses_the_independent_valve_search(load_scene):
    scene = load_scene("scene_basic")
    record = {
        "scene": scene,
        "question": "Which smallest set of valves isolates a leak on pipe P (n0 to n1)? A",
        "answer": [],
    }
    assert solver.leak_valves(scene, record["question"]) == []
    assert agrees(record) == (True, True)


def test_stored_benchmarks_agree_with_the_independent_solver():
    checked = 0
    for version in ("v1", "v1.1", "v1-extra"):
        for path in sorted((ROOT / "benchmark" / version).glob("**/task.json")):
            record = json.loads(path.read_text())
            ok, _ = agrees(record)
            assert ok, f"{version} {record['task_id']}"
            checked += 1
    assert checked == 80 + 80 + 40


def test_missing_wntr_fails_closed(cfg, in_tmp, load_scene, monkeypatch):
    class NeedsWntr(FakeFamily):
        def answer(self, scene, question):
            import wntr  # noqa: F401

            return ["F1", "F3"]

    monkeypatch.setattr(families, "load_family", lambda cfg: NeedsWntr())
    monkeypatch.setitem(sys.modules, "wntr", None)
    scene = load_scene("scene_basic")
    write_task(in_tmp / "benchmark" / "v1" / "frontier" / "p", "p", scene, ["F1", "F3"])
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["ok"] is False
    assert result["mismatches"] == ["p"]


def test_missing_primary_version_fails_closed(cfg, in_tmp, load_scene):
    scene = load_scene("scene_basic")
    write_task(in_tmp / "benchmark" / "v1.1" / "easy" / "b", "b", scene, ["F1", "F3"])
    result = answer_check(cfg, in_tmp / "benchmark")
    assert result["ok"] is False
    assert result["checked"] == 0
