import importlib

import numpy as np
from PIL import Image

from ..base import ParamSpec, Task
from . import answer, degrade, prompt, render, scene, validate

STRETCH_MODULES = {
    "leak": "pointbreak.families.pipenet.leak",
    "pressure": "pointbreak.families.pipenet.pressure",
}
LEAK_FRAGMENT = "Which smallest set of valves isolates a leak"
PRESSURE_FRAGMENT = "Which fixture has the lowest pressure?"


class PipeNet:
    name = "pipenet"
    system_prompt = prompt.SYSTEM_PROMPT

    def __init__(self, params: dict[str, ParamSpec], question_types: tuple[str, ...] = ("reach",)):
        unknown = [name for name in question_types if name not in ("reach", *STRETCH_MODULES)]
        if unknown:
            raise ValueError(f"unknown question types: {unknown}")
        self.params = params
        self.question_types = tuple(question_types)

    def sample_scene(self, params: dict, rng: np.random.Generator) -> dict:
        return scene.sample_scene(params, rng)

    def make_question(self, scene_: dict, rng: np.random.Generator) -> str:
        if self.question_types == ("reach",):
            return prompt.formal_question()
        kind = self.question_types[rng.integers(len(self.question_types))]
        if kind == "reach":
            return prompt.formal_question()
        return importlib.import_module(STRETCH_MODULES[kind]).make_question(scene_, rng)

    def answer(self, scene_: dict, question: str) -> list[str]:
        if question == prompt.formal_question():
            return answer.answer(scene_, question)
        if LEAK_FRAGMENT in question:
            return importlib.import_module(STRETCH_MODULES["leak"]).answer(scene_, question)
        if PRESSURE_FRAGMENT in question:
            return importlib.import_module(STRETCH_MODULES["pressure"]).answer(scene_, question)
        raise ValueError(f"unknown question: {question!r}")

    def render(self, scene_: dict, params: dict, rng: np.random.Generator) -> Image.Image:
        return degrade.degrade(render.draw_clean(scene_, rng), params["degradation"], rng)

    def validate(self, task: Task) -> list[str]:
        return validate.validate(task)
