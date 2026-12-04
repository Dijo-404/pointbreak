import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from pointbreak.attribution import run as mod
from pointbreak.attribution.classify import CLASSES
from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.families.pipenet import PipeNet

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    loaded = load_config(CONFIG)
    (tmp_path / "config.yaml").write_text(CONFIG.read_text())
    monkeypatch.chdir(tmp_path)
    return loaded


def write_calls(alias: str, rows: list[tuple]) -> None:
    folder = Path("runs") / "main" / alias
    folder.mkdir(parents=True)
    columns = [
        "index",
        "x_pipes",
        "x_cross",
        "x_degr",
        "task_id",
        "correct",
        "parse_fail",
        "parsed",
    ]
    pd.DataFrame(rows, columns=columns).to_parquet(folder / "calls.parquet")


def row(index, task_id, parsed, correct=False):
    raw = None if parsed is None else json.dumps(parsed)
    return (index, 0.1, 0.2, 0.3, task_id, correct, parsed is None, raw)


def exclusive(entry: dict) -> dict:
    return {name: value for name, value in entry.items() if name != "consistent"}


@pytest.fixture
def fake(load_scene, monkeypatch):
    built = []

    def build(family, x, index, global_seed):
        built.append((family.name, x, index, global_seed))
        return SimpleNamespace(task_id=f"t{index}", scene=load_scene("scene_overpass"))

    monkeypatch.setattr(mod, "build_task", build)
    return built


def test_counts_wrong_parsed_rows_only(cfg, fake):
    write_calls(
        "luna",
        [
            row(5, "t5", ["F9"]),
            row(2, "t2", ["F9"]),
            row(3, "t3", ["F1", "F2", "F3"]),
            row(4, "t4", ["F1"], correct=True),
            row(6, "t6", None),
        ],
    )
    write_calls("haiku", [row(1, "t1", ["F1"], correct=True)])
    report = mod.run_attribution(cfg, "main")
    assert list(report) == ["haiku", "luna"]
    assert all(set(exclusive(entry)) == set(CLASSES) for entry in report.values())
    assert all(c == {"count": 0, "task_ids": []} for c in exclusive(report["haiku"]).values())
    assert report["luna"]["other"] == {"count": 3, "task_ids": ["t2", "t3", "t5"]}
    assert sum(c["count"] for c in exclusive(report["luna"]).values()) == 3
    assert ("pipenet", (0.1, 0.2, 0.3), 5, cfg.global_seed) in fake
    assert len(fake) == 3
    text = Path("reports/attribution.json").read_text()
    assert text == json.dumps(report, indent=2, sort_keys=True) + "\n"


def test_consistent_counts_sit_beside_the_exclusive_ones(cfg, fake):
    write_calls(
        "luna", [row(3, "t3", ["F1", "F2", "F3"]), row(1, "t1", ["F3"]), row(5, "t5", ["F9"])]
    )
    write_calls("haiku", [row(2, "t2", ["F2"], correct=True)])
    report = mod.run_attribution(cfg, "main")
    luna = report["luna"]
    assert list(luna["consistent"]) == CLASSES[:-1]
    assert luna["consistent"] == {
        "crossing_as_joint": {"count": 1, "task_ids": ["t3"]},
        "valve_ignored": {"count": 1, "task_ids": ["t3"]},
        "valve_misread": {"count": 1, "task_ids": ["t3"]},
        "label_error": {"count": 2, "task_ids": ["t1", "t3"]},
    }
    assert luna["other"] == {"count": 2, "task_ids": ["t3", "t5"]}
    assert luna["label_error"] == {"count": 1, "task_ids": ["t1"]}
    assert all(c == {"count": 0, "task_ids": []} for c in report["haiku"]["consistent"].values())


def test_report_is_identical_across_runs(cfg, fake):
    write_calls("luna", [row(3, "t3", ["F1", "F2", "F3"]), row(1, "t1", ["F3"])])
    first = mod.run_attribution(cfg, "main")
    text = Path("reports/attribution.json").read_text()
    assert mod.run_attribution(cfg, "main") == first
    assert Path("reports/attribution.json").read_text() == text


def test_task_id_mismatch_raises_and_writes_nothing(cfg, fake):
    write_calls("haiku", [row(1, "wrong", ["F1"])])
    with pytest.raises(ValueError, match="wrong"):
        mod.run_attribution(cfg, "main")
    assert not Path("reports/attribution.json").exists()


def test_a_run_without_calls_raises(cfg):
    with pytest.raises(FileNotFoundError):
        mod.run_attribution(cfg, "main")


def test_real_tasks_rebuild_and_classify(cfg):
    family = PipeNet(cfg.params)
    x = (0.1, 0.0, 0.0)
    task = build_task(family, x, 7, cfg.global_seed)
    every = sorted(task.scene["fixtures"])
    assert every != task.answer
    write_calls("haiku", [(7, *x, task.task_id, False, False, json.dumps(every))])
    report = mod.run_attribution(cfg, "main")
    assert sum(c["count"] for c in exclusive(report["haiku"]).values()) == 1
