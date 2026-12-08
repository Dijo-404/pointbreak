import numpy as np
from PIL import Image

from ..base import ParamSpec, Task
from ..pipenet import degrade
from . import answer, prompt, render, scene, validate


class Circuit:
    name = "circuit"
    system_prompt = prompt.SYSTEM_PROMPT

    def __init__(self, params: dict[str, ParamSpec]):
        self.params = params

    def sample_scene(self, params: dict, rng: np.random.Generator) -> dict:
        return scene.sample_scene(params, rng)

    def make_question(self, scene_: dict, rng: np.random.Generator) -> str:
        return prompt.formal_question()

    def answer(self, scene_: dict, question: str) -> list[str]:
        return answer.answer(scene_, question)

    def render(self, scene_: dict, params: dict, rng: np.random.Generator) -> Image.Image:
        return degrade.degrade(render.draw_clean(scene_), params["degradation"], rng)

    def validate(self, task: Task) -> list[str]:
        return validate.validate(task)
