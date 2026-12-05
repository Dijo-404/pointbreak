import importlib.util
import json
import random
import sys
from pathlib import Path

import pandas as pd
import pytest

from pointbreak.attribution import laya
from pointbreak.config import load_config
from pointbreak.harness.cache import SqliteCache
from pointbreak.harness.types import Mode

CFG = load_config(Path(__file__).parents[1] / "config.yaml")


class FakePredictor:
    def __init__(self, rule):
        self.rule = rule

    def predict(self, state, questions):
        return {
            "answers": {name: {"noul": self.rule(state, name)} for name in questions},
            "routing": {"model": "fake"},
        }


def yes(state, name):
    return 0.95 if name == "crossing_as_joint" and "joint" in state else 0.05


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def setup(calls, labels, reasoning):
    Path("reports").mkdir(exist_ok=True)
    attribution = {
        alias: {
            **{
                name: {"count": len(ids), "task_ids": ids}
                for name, ids in labels.get(alias, {}).items()
            },
            "consistent": {},
        }
        for alias in ("haiku", "luna")
    }
    Path("reports/attribution.json").write_text(json.dumps(attribution))
    cache = SqliteCache(Path("cache/responses.db"))
    for alias, rows in calls.items():
        path = Path("runs/main") / alias / "calls.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows, columns=["task_id", "correct", "parse_fail"]).to_parquet(path)
        for task_id, text in reasoning.items():
            cache.put(f"{alias}:{task_id}", CFG.models[alias].id, task_id, text, {})
    Path("phrasing").mkdir(exist_ok=True)
    Path("phrasing/templates.json").write_text(
        json.dumps(
            [
                {"id": "a", "text": "Which fixtures get water past {valve}?"},
                {"id": "b", "text": "Is the tank full?"},
            ]
        )
    )


def small_fixture():
    calls = {
        "haiku": [
            ("t1", False, False),
            ("t2", False, False),
            ("t3", False, False),
            ("t4", True, False),
        ],
        "luna": [("t5", False, True)],
    }
    labels = {
        "haiku": {"crossing_as_joint": ["t1"], "valve_ignored": ["t2"], "valve_misread": ["t3"]},
        "luna": {"label_error": []},
    }
    reasoning = {
        "t1": "joint here",
        "t2": "joint and valves open",
        "t3": "plain",
        "t4": "ok",
        "t5": "x",
    }
    setup(calls, labels, reasoning)


def test_record_writes_documented_shape(workdir, monkeypatch):
    small_fixture()
    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(yes))
    report = laya.run_laya(CFG, "main", Mode.record)
    assert set(report) == {"model", "checks", "flagged", "agreement", "calibration"}
    assert report["model"] == {"id": laya.MODEL_ID, "revision": laya.REVISION}
    failure = [c for c in report["checks"] if c["task_id"] is not None]
    assert len(failure) == 3 * 4
    assert set(failure[0]) == {"kind", "task_id", "alias", "answer", "probability", "label"}
    phrasing = [c for c in report["checks"] if c["task_id"] is None]
    assert [c["kind"] for c in phrasing] == ["phrasing:a", "phrasing:b"]
    assert json.loads(laya.REPORT.read_text()) == report


def test_agreement_arithmetic(workdir, monkeypatch):
    small_fixture()
    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(yes))
    agreement = laya.run_laya(CFG, "main", Mode.record)["agreement"]
    # t1 yes/crossing ok, t2 yes/valve_ignored miss, t3 no/misread ok
    assert agreement["crossing_as_joint"] == pytest.approx(2 / 3)
    # t2 no/valve_ignored miss, t1 and t3 ok
    assert agreement["valve_ignored"] == pytest.approx(2 / 3)
    assert agreement["label_error"] == 1.0


def test_probabilities_answers_and_labels_carried(workdir, monkeypatch):
    small_fixture()
    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(yes))
    checks = laya.run_laya(CFG, "main", Mode.record)["checks"]
    crossing = {c["task_id"]: c for c in checks if c["kind"] == "crossing_as_joint"}
    assert crossing["t1"] == {
        "kind": "crossing_as_joint",
        "task_id": "t1",
        "alias": "haiku",
        "answer": "yes",
        "probability": pytest.approx(0.95),
        "label": "crossing_as_joint",
    }
    assert crossing["t2"]["answer"] == "yes"
    assert crossing["t2"]["label"] == "valve_ignored"
    assert crossing["t3"]["answer"] == "no"
    assert crossing["t3"]["probability"] == pytest.approx(0.95)


def test_cap_and_order(workdir, monkeypatch):
    names = [f"t{i:03d}" for i in range(105)]
    shuffled = names[:]
    random.Random(1).shuffle(shuffled)
    calls = {
        "haiku": [(t, False, False) for t in shuffled],
        "luna": [],
    }
    labels = {"haiku": {"other": names}}
    setup(calls, labels, {t: "text" for t in names})
    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(yes))
    checks = laya.run_laya(CFG, "main", Mode.record)["checks"]
    checked = {c["task_id"] for c in checks if c["task_id"] is not None}
    assert checked == set(names[:100])
    assert len([c for c in checks if c["kind"] == "crossing_as_joint"]) == 100


def test_calibration_counts_only_confident_checks(workdir, monkeypatch):
    small_fixture()

    def rule(state, name):
        return 0.6 if name == "label_error" else yes(state, name)

    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(rule))
    calibration = laya.run_laya(CFG, "main", Mode.record)["calibration"]
    assert calibration["id"] == laya.MODEL_ID
    assert calibration["revision"] == laya.REVISION
    assert "not calibrated" in calibration["caveat"]
    # 3 calls x 3 classes at probability 0.95; label_error at 0.6 is excluded.
    # Agreement on those 9 checks is 2 + 2 + 2 out of 9.
    assert calibration["n"] == 9
    assert calibration["accuracy"] == pytest.approx(6 / 9)


def test_phrasing_flags_template_answered_no(workdir, monkeypatch):
    small_fixture()

    def rule(state, name):
        return 0.95 if name.startswith("phrasing:") and "valve" in state else 0.05

    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(rule))
    report = laya.run_laya(CFG, "main", Mode.record)
    assert report["flagged"] == ["phrasing:b"]
    phrasing = {c["kind"]: c for c in report["checks"] if c["task_id"] is None}
    assert phrasing["phrasing:a"]["answer"] == "yes"
    assert phrasing["phrasing:b"]["answer"] == "no"
    assert phrasing["phrasing:b"]["label"] is None


def test_replay_needs_no_predictor(workdir, monkeypatch):
    small_fixture()
    monkeypatch.setattr(laya, "_predictor", lambda: FakePredictor(yes))
    recorded = laya.run_laya(CFG, "main", Mode.record)

    def no_model():
        raise AssertionError("replay must not load a model")

    monkeypatch.setattr(laya, "_predictor", no_model)
    assert laya.run_laya(CFG, "main", Mode.replay) == recorded


def test_missing_extra_message(monkeypatch):
    monkeypatch.setitem(sys.modules, "laya", None)
    with pytest.raises(ImportError, match=r"install the laya extra \(uv sync --extra laya\)"):
        laya._predictor()


@pytest.mark.skipif(importlib.util.find_spec("laya") is None, reason="laya extra not installed")
def test_real_model_loads():
    assert callable(laya._predictor().predict)
