import json
import shutil
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.build import build_task, encode
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.families.base import Task
from pointbreak.families.circuit import Circuit, answer, crossing, guard, prompt, render
from pointbreak.families.circuit.schema import Scene
from pointbreak.io import png_bytes
from pointbreak.search import DIALS
from test_circuit_answer import build, series

ROOT = Path(__file__).resolve().parents[1]
LONG = 1024
REACH = (0.2, 0.8)
POINTS = [
    {"n_pipes": 6, "crossing_rate": 0.0, "degradation": 0.0},
    {"n_pipes": 12, "crossing_rate": 0.2, "degradation": 0.3},
    {"n_pipes": 20, "crossing_rate": 0.3, "degradation": 0.0},
    {"n_pipes": 30, "crossing_rate": 0.4, "degradation": 0.8},
]


@pytest.fixture
def setup(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.circuit.yaml", tmp_path / "config.yaml")
    monkeypatch.chdir(tmp_path)
    cfg = load_config()
    return load_family(cfg), cfg


def make(setup, params, index):
    family, cfg = setup
    return build_task(family, encode(params, family.params), index, cfg.global_seed)


def blank(scene, stored=()):
    image = Image.new("RGB", (1, 1))
    return Task("t", "circuit", {}, 0, scene, prompt.formal_question(), list(stored), image)


def test_config_loads_the_circuit_family(setup):
    family, cfg = setup
    assert family.name == "circuit"
    assert set(cfg.params) == set(DIALS)


@pytest.mark.parametrize("params", POINTS)
def test_built_tasks_are_sound(setup, params):
    for index in range(3):
        task = make(setup, params, index)
        Scene.model_validate(task.scene)
        assert task.answer == answer.lit(task.scene)
        assert guard.check(task.scene, LONG, *REACH) is None
        assert setup[0].validate(task) == []
        assert max(task.image.size) == 1024
        assert len(crossing.find(task.scene)) == round(params["crossing_rate"] * params["n_pipes"])
        parts = len(task.scene["fixtures"]) + len(task.scene["valves"])
        assert parts == params["n_pipes"]


@pytest.mark.parametrize("params", POINTS)
def test_same_seed_gives_identical_bytes(setup, params):
    first, again = make(setup, params, 4), make(setup, params, 4)
    assert png_bytes(first.image) == png_bytes(again.image)
    assert json.dumps(first.scene, sort_keys=True) == json.dumps(again.scene, sort_keys=True)
    assert png_bytes(make(setup, params, 5).image) != png_bytes(first.image)


def test_lit_agrees_with_current_flow(setup):
    for params in POINTS:
        for index in range(4):
            scene = make(setup, params, index).scene
            drawn = answer.currents(scene)
            assert answer.lit(scene) == sorted(k for k, amps in drawn.items() if amps > 1e-9)


def test_crossings_are_hops_and_only_junctions_get_dots(setup):
    scene = make(setup, POINTS[2], 0).scene
    plan = render._plan(scene, LONG)
    unit = plan.unit
    points = [((x + 1) * unit, (y + 1) * unit) for (x, y), _, _ in crossing.find(scene)]
    assert points and sorted(plan.hops) == sorted(points)
    assert not set(points) & set(plan.dots)
    degree = {n: sum(n in e for e in scene["edges"]) for n in scene["nodes"]}
    expected = sorted(plan.nodes[n] for n, d in degree.items() if d >= 3)
    assert sorted(plan.dots) == expected


def test_labels_clear_of_wires_and_each_other(setup):
    for params in POINTS:
        scene = make(setup, params, 1).scene
        assert render.label_problems(scene, LONG) == []
        assert len(render.label_boxes(scene, LONG)) == 1 + len(scene["fixtures"]) + len(
            scene["valves"]
        )


def test_flipping_a_switch_keeps_the_layout(setup):
    scene = make(setup, POINTS[3], 0).scene
    base = render.label_boxes(scene, LONG)
    for valve in scene["valves"]:
        valve["closed"] = not valve["closed"]
        assert render.label_boxes(scene, LONG) == base
        valve["closed"] = not valve["closed"]


def test_label_without_room_is_reported(setup, monkeypatch):
    scene = make(setup, POINTS[0], 0).scene
    monkeypatch.setattr(render, "_spot", lambda *args: None)
    assert "no clear spot" in render.label_problems(scene, LONG)[0]
    assert guard.check(scene, LONG, *REACH)[0] == "illegible"


def test_validate_flags_a_wrong_stored_answer(setup):
    family, _ = setup
    task = make(setup, POINTS[1], 0)
    task.answer = [*task.answer, "L99"]
    assert family.validate(task)[0].startswith("answer:")


def test_validate_flags_a_trivial_scene(setup):
    family, _ = setup
    scene = series(True)
    problems = family.validate(blank(scene, answer.lit(scene)))
    assert any(p.startswith("trivial_answer") for p in problems)


def test_validate_flags_a_broken_scene(setup):
    family, _ = setup
    scene = series(True)
    scene["nodes"]["n11"] = [0, 0]
    assert family.validate(blank(scene))[0].startswith("schema:")


def test_guard_flags_a_crossing_that_changes_nothing(setup, monkeypatch):
    scene = make(setup, POINTS[2], 0).scene
    monkeypatch.setattr(crossing, "as_junctions", lambda s: s)
    assert guard.check(scene, LONG, *REACH)[0] == "crossing_independent"


def test_schema_rejects_a_node_sitting_on_a_wire():
    scene = build([((0, 0), (2, 0))], ((0, 1), (0, 0)), lamps=[((0, 1), (1, 1))])
    scene["nodes"]["n10"] = [1, 0]
    with pytest.raises(ValueError, match="lies on the wire"):
        Scene.model_validate(scene)


def test_schema_rejects_a_component_on_a_long_run():
    scene = build([((0, 0), (2, 0))], ((0, 1), (0, 0)), lamps=[((0, 1), (1, 1))])
    scene["fixtures"]["L2"] = ["n00", "n20"]
    with pytest.raises(ValueError, match="length one"):
        Scene.model_validate(scene)


def test_render_follows_the_config_it_was_given(setup):
    scene = make(setup, POINTS[0], 0).scene
    assert abs(max(render.draw_clean(scene, 512).size) - 512) <= 2


def test_family_reads_only_the_config_it_was_given(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg = load_config(ROOT / "config.circuit.yaml")
    family = load_family(cfg)
    task = build_task(family, encode(POINTS[1], family.params), 0, cfg.global_seed)
    assert max(task.image.size) == pytest.approx(cfg.settings.image_long_side, abs=2)
    assert family.validate(task) == []


def test_validate_uses_the_reach_bounds_it_was_given(setup):
    _, cfg = setup
    task = make(setup, POINTS[1], 0)
    strict = Circuit(cfg.params, cfg.settings.image_long_side, (0.99, 1.0))
    assert any(p.startswith("trivial_answer") for p in strict.validate(task))
