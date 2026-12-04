import copy
import json
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.config import load_config
from pointbreak.emit import run as run_module
from pointbreak.emit import write as write_module
from pointbreak.emit.run import run_emit
from pointbreak.emit.twins import find_flip
from pointbreak.families.pipenet import answer as pipe_answer

ROOT = Path(__file__).resolve().parent.parent
X = (0.5, 0.5, 0.5)


class FakeFamily:
    name = "pipenet"
    system_prompt = ""

    def __init__(self, params, scene, drop_rate=0.0):
        self.params = params
        self.scene = scene
        self.drop_rate = drop_rate

    def sample_scene(self, params, rng):
        scene = copy.deepcopy(self.scene)
        if rng.random() < self.drop_rate:
            scene["valves"] = []
        return scene

    def make_question(self, scene, rng):
        return "which fixtures receive water?"

    def answer(self, scene, question):
        return pipe_answer.answer(scene, question)

    def render(self, scene, params, rng):
        return Image.new("RGB", (8, 8))

    def validate(self, task):
        return []


@pytest.fixture
def cfg():
    cfg = load_config(ROOT / "config.yaml")
    cfg.emit.per_tier = 3
    cfg.emit.reference = "haiku"
    cfg.params["n_pipes"] = replace(cfg.params["n_pipes"], high=48)
    return cfg


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_find_flip_returns_first_changing_valve(cfg, load_scene):
    family = FakeFamily(cfg.params, load_scene("scene_basic"))
    assert find_flip(family, X, 3000, cfg.global_seed) == "V1"


def test_find_flip_skips_valve_that_does_not_change_answer(cfg, load_scene):
    scene = load_scene("scene_overpass")
    scene["valves"].reverse()
    family = FakeFamily(cfg.params, scene)
    assert find_flip(family, X, 3000, cfg.global_seed) == "V1"


def test_find_flip_none_without_valves(cfg, load_scene):
    scene = load_scene("scene_basic")
    scene["valves"] = []
    family = FakeFamily(cfg.params, scene)
    assert find_flip(family, X, 3000, cfg.global_seed) is None


def test_find_flip_none_when_no_valve_matters(cfg, load_scene):
    scene = load_scene("scene_overpass")
    scene["valves"] = [v for v in scene["valves"] if v["label"] == "V2"]
    family = FakeFamily(cfg.params, scene)
    assert find_flip(family, X, 3000, cfg.global_seed) is None


def test_run_emit_writes_once_with_aliases_and_twins(cfg, load_scene, in_tmp, monkeypatch):
    for alias, coef in (("haiku", [-4.0, 8.0, 0.0, 0.0]), ("luna", [0.0, 0.0, 0.0, 0.0])):
        folder = in_tmp / "runs" / "main" / alias
        folder.mkdir(parents=True)
        (folder / "fits.json").write_text(json.dumps({"model": alias, "coef": coef}))

    family = FakeFamily(cfg.params, load_scene("scene_basic"), drop_rate=0.5)
    monkeypatch.setattr(run_module, "load_family", lambda c: family)
    calls = []

    def recorder(cfg_, entries, fits, out):
        calls.append((entries, fits, out))
        return out

    monkeypatch.setattr(write_module, "write_benchmark", recorder)

    out = in_tmp / "benchmark"
    assert run_emit(cfg, "main", "haiku", out) == out
    assert len(calls) == 1
    entries, fits, _ = calls[0]
    assert set(fits) == {"haiku", "luna"}
    assert all(set(e.p_hat) == {"haiku", "luna"} for e in entries)
    frontier = [e for e in entries if e.tier == "frontier"]
    assert frontier and all(e.twin is not None for e in frontier)
    assert all(e.twin.task_id != e.task.task_id for e in frontier)

    kinds = {
        json.loads(x)["kind"]
        for x in (in_tmp / "reports/rejections.jsonl").read_text().splitlines()
    }
    assert "twin_invalid" in kinds


def test_run_emit_rejects_other_reference(cfg, in_tmp):
    with pytest.raises(ValueError):
        run_emit(cfg, "main", "luna", in_tmp / "benchmark")
