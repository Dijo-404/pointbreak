import shutil
import sys
import types
from pathlib import Path

import numpy as np
import pytest

import pointbreak.families.pipenet.scene as scene_module
from pointbreak.families.pipenet import PipeNet, answer, prompt

ROOT = Path(__file__).resolve().parents[1]
LEAK = "pointbreak.families.pipenet.leak"
PRESSURE = "pointbreak.families.pipenet.pressure"
LEAK_ANSWER = ["FAKE_LEAK"]
PRESSURE_ANSWER = ["FAKE_PRESSURE"]


@pytest.fixture(autouse=True)
def isolated_run(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)


def fake_module(name, fragment, result):
    module = types.ModuleType(name)
    module.make_question = lambda scene, rng: f"{fragment} {prompt.ANSWER_FORMAT_LINE}"
    module.answer = lambda scene, question: list(result)
    return module


@pytest.fixture
def fakes(monkeypatch):
    leak_text = "Which smallest set of valves isolates a leak on pipe P (n0 to n1)?"
    leak = fake_module("leak", leak_text, LEAK_ANSWER)
    pressure = fake_module("pressure", "Which fixture has the lowest pressure?", PRESSURE_ANSWER)
    monkeypatch.setitem(sys.modules, LEAK, leak)
    monkeypatch.setitem(sys.modules, PRESSURE, pressure)


SCENES = [(8, 0.0, 1), (20, 0.3, 2), (48, 0.6, 5000)]


def sampled(n_pipes, crossing_rate, seed):
    params = {"n_pipes": n_pipes, "crossing_rate": crossing_rate}
    return scene_module.sample_scene(params, np.random.default_rng(seed)), params


@pytest.mark.parametrize("n_pipes,crossing_rate,seed", SCENES)
def test_default_matches_current_behaviour(n_pipes, crossing_rate, seed):
    scene, params = sampled(n_pipes, crossing_rate, seed)
    for family in (PipeNet(params), PipeNet(params, ("reach",))):
        rng = np.random.default_rng(seed)
        state = rng.bit_generator.state
        question = family.make_question(scene, rng)
        assert question == prompt.formal_question()
        assert rng.bit_generator.state == state
        assert family.answer(scene, question) == answer.answer(scene, question)


def test_default_path_does_not_import_stretch_modules(monkeypatch):
    scene, params = sampled(8, 0.0, 1)
    monkeypatch.delitem(sys.modules, LEAK, raising=False)
    monkeypatch.delitem(sys.modules, PRESSURE, raising=False)
    family = PipeNet(params)
    family.answer(scene, family.make_question(scene, np.random.default_rng(1)))
    assert LEAK not in sys.modules and PRESSURE not in sys.modules


def test_three_types_cover_every_answer_source(fakes):
    scene, params = sampled(8, 0.0, 1)
    family = PipeNet(params, ("reach", "leak", "pressure"))
    seen = {}
    for seed in range(40):
        question = family.make_question(scene, np.random.default_rng(seed))
        seen.setdefault(question, family.answer(scene, question))
    assert seen[prompt.formal_question()] == answer.answer(scene, prompt.formal_question())
    assert [v for q, v in seen.items() if "isolates a leak" in q] == [LEAK_ANSWER]
    assert [v for q, v in seen.items() if "lowest pressure" in q] == [PRESSURE_ANSWER]
    assert len(seen) == 3


def test_unknown_question_text_raises(fakes):
    scene, params = sampled(8, 0.0, 1)
    with pytest.raises(ValueError):
        PipeNet(params).answer(scene, "Which fixture is the tallest?")


def test_unknown_type_name_raises():
    with pytest.raises(ValueError):
        PipeNet({}, ("reach", "bogus"))
