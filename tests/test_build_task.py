import copy

import numpy as np
from PIL import Image

from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.families.pipenet.answer import answer as pipenet_answer


class FakeFamily:
    name = "fake"
    system_prompt = ""

    def __init__(self, scene):
        self.params = load_config().params
        self._scene = scene
        self.render_draws = []

    def sample_scene(self, params, rng):
        rng.random()
        return copy.deepcopy(self._scene)

    def make_question(self, scene, rng):
        return "q"

    def answer(self, scene, question):
        return pipenet_answer(scene, question)

    def render(self, scene, params, rng):
        self.render_draws.append(float(rng.random()))
        return Image.new("RGB", (4, 4))

    def validate(self, task):
        return []


def test_flip_toggles_one_valve_and_keeps_render_rng(load_scene):
    family = FakeFamily(load_scene("scene_basic"))
    base = build_task(family, (0.5, 0.5, 0.5), 0, 1)
    twin = build_task(family, (0.5, 0.5, 0.5), 0, 1, flip="V1")
    assert base.answer != twin.answer
    assert base.task_id != twin.task_id
    assert family.render_draws[0] == family.render_draws[1]


def test_name_fixtures_sets_names_without_drawing(load_scene):
    family = FakeFamily(load_scene("scene_basic"))
    plain = build_task(family, (0.5, 0.5, 0.5), 0, 1)
    named = build_task(
        family,
        (0.5, 0.5, 0.5),
        0,
        1,
        name_fixtures=lambda scene: {label: f"name {label}" for label in scene["fixtures"]},
    )
    assert named.scene["names"]["F1"] == "name F1"
    assert plain.scene["names"] == {}
    assert family.render_draws[0] == family.render_draws[1]
    assert isinstance(np.random.default_rng(0), np.random.Generator)
