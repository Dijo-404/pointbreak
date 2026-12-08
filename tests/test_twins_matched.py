import copy
import json
import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.emit import run as run_module
from pointbreak.emit import v11
from pointbreak.emit.tiers import select
from pointbreak.emit.twins import find_flip, reach
from pointbreak.families.pipenet import PipeNet
from pointbreak.families.pipenet import answer as pipe_answer
from pointbreak.rejections import muted

ROOT = Path(__file__).resolve().parent.parent
X = (0.5, 0.5, 0.5)
BAND = (0.2, 0.8)


def make_scene(branches):
    nodes, edges, fixtures, valves = ["s", "t"], [["s", "t"]], {}, []
    for i, (label, closed, count) in enumerate(branches):
        node = f"b{i}"
        nodes.append(node)
        edges.append(["t", node])
        if label:
            valves.append({"label": label, "edge": ["t", node], "closed": closed})
        for _ in range(count):
            name = f"F{len(fixtures) + 1}"
            nodes.append(f"n{name}")
            edges.append([node, f"n{name}"])
            fixtures[name] = f"n{name}"
    return {
        "nodes": nodes,
        "edges": edges,
        "source": "s",
        "fixtures": fixtures,
        "valves": valves,
    }


FIRST_OUT_OF_BAND = make_scene([("V1", True, 2), ("V2", False, 1), (None, False, 2)])
CLOSEST_REACH = make_scene([("V1", False, 2), ("V2", False, 1), ("V3", True, 2), (None, False, 3)])
LABEL_TIE = make_scene([("V10", False, 1), ("V2", False, 1), ("V3", True, 1), (None, False, 2)])
NO_IN_BAND_TWIN = make_scene([("V1", True, 2), (None, False, 2)])
NO_IN_BAND_LOW = make_scene([("V1", False, 4), ("V2", True, 1)])
BASE_OUT_OF_BAND = make_scene([("V1", False, 1), (None, False, 4)])


class FakeFamily:
    name = "pipenet"
    system_prompt = ""

    def __init__(self, params, scene, bad_scene=None):
        self.params = params
        self.scene = scene
        self.bad_scene = bad_scene

    def sample_scene(self, params, rng):
        bad = self.bad_scene is not None and rng.random() < 0.5
        return copy.deepcopy(self.bad_scene if bad else self.scene)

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
def sloped():
    return {
        "haiku": np.array([-4.0, 8.0, 0.0, 0.0]),
        "luna": np.array([0.0, 0.0, 0.0, 0.0]),
    }


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def flip(cfg, scene, strategy):
    family = FakeFamily(cfg.params, scene)
    return find_flip(family, X, 3000, cfg.global_seed, strategy, BAND)


def test_matched_skips_first_flip_when_twin_out_of_band(cfg):
    assert flip(cfg, FIRST_OUT_OF_BAND, "first") == "V1"
    assert flip(cfg, FIRST_OUT_OF_BAND, "matched") == "V2"


def test_matched_prefers_reach_closest_to_base(cfg):
    assert flip(cfg, CLOSEST_REACH, "first") == "V1"
    assert flip(cfg, CLOSEST_REACH, "matched") == "V2"


def test_matched_breaks_ties_by_natural_label_order(cfg):
    assert flip(cfg, LABEL_TIE, "matched") == "V2"


@pytest.mark.parametrize("scene", [NO_IN_BAND_TWIN, NO_IN_BAND_LOW])
def test_matched_rejects_twin_out_of_band(cfg, scene):
    assert flip(cfg, scene, "first") is not None
    assert flip(cfg, scene, "matched") is None


def test_matched_rejects_base_out_of_band(cfg):
    assert flip(cfg, BASE_OUT_OF_BAND, "first") == "V1"
    assert flip(cfg, BASE_OUT_OF_BAND, "matched") is None


def test_matched_needs_band(cfg):
    family = FakeFamily(cfg.params, FIRST_OUT_OF_BAND)
    with pytest.raises(ValueError):
        find_flip(family, X, 3000, cfg.global_seed, "matched")


def test_unknown_strategy_raises(cfg):
    family = FakeFamily(cfg.params, FIRST_OUT_OF_BAND)
    with pytest.raises(ValueError):
        find_flip(family, X, 3000, cfg.global_seed, "nearest", BAND)


def test_select_replaces_frontier_task_without_matched_twin(cfg, sloped, in_tmp):
    family = FakeFamily(cfg.params, FIRST_OUT_OF_BAND, bad_scene=NO_IN_BAND_TWIN)
    first = select(cfg, family, sloped)
    matched = select(cfg, family, sloped, "matched")

    def frontier(entries):
        return [e for e in entries if e.tier == "frontier"]

    def others(entries):
        return [(e.index, e.task.task_id) for e in entries if e.tier != "frontier"]

    assert len(frontier(first)) == len(frontier(matched)) == 3
    assert {e.index for e in frontier(first)} != {e.index for e in frontier(matched)}
    assert others(first) == others(matched)
    low, high = BAND
    for e in frontier(matched):
        twin = build_task(family, e.x, e.index, cfg.global_seed, flip=e.flip)
        assert low <= reach(e.task) <= high
        assert low <= reach(twin) <= high
        assert sorted(twin.answer) != sorted(e.task.answer)


def test_default_strategy_keeps_v1_twin_choice():
    benchmark = ROOT / "benchmark" / "v1"
    if not benchmark.is_dir():
        pytest.skip("benchmark/v1 not present")
    cfg = load_config(ROOT / "config.yaml")
    family = PipeNet(cfg.params)
    for path in sorted(benchmark.glob("frontier/*/task.json"))[:8]:
        record = json.loads(path.read_text())
        twin = json.loads((path.parent / "twin" / "task.json").read_text())
        with muted():
            found = find_flip(family, tuple(record["x"]), record["index"], cfg.global_seed)
        assert found == twin["flip"]


def test_v11_manifest_lists_twin_reach_and_checks(cfg, in_tmp, monkeypatch):
    shutil.copy(ROOT / "config.yaml", in_tmp / "config.yaml")
    for alias in ("haiku", "luna"):
        folder = in_tmp / "runs" / "main" / alias
        folder.mkdir(parents=True)
        fit = {"coef": [-4.0, 8.0, 0.0, 0.0] if alias == "haiku" else [0.0] * 4, "pointbreaks": {}}
        (folder / "fits.json").write_text(json.dumps(fit))
    family = FakeFamily(cfg.params, FIRST_OUT_OF_BAND, bad_scene=NO_IN_BAND_TWIN)
    monkeypatch.setattr(run_module, "load_family", lambda c: family)
    monkeypatch.setattr(v11, "load_family", lambda c: family)

    out = in_tmp / "bench"
    checks = v11.run_v11(cfg, "main", "haiku", out)
    assert checks["ok"]
    assert checks["twins"] == checks["twins_in_band"] == checks["twins_answer_differs"] == 3
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["twin_strategy"] == "matched"
    assert manifest["checks"] == checks
    assert len(manifest["twins"]) == 3
    for row in manifest["twins"]:
        assert row["flipped_valve"] == "V2"
        assert (row["reach_base"], row["reach_twin"]) == (0.6, 0.4)

    (out / "manifest.json").write_text(json.dumps({"files": {}}))
    with pytest.raises(ValueError):
        v11.run_v11(cfg, "main", "haiku", out)
