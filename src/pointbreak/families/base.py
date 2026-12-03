from dataclasses import dataclass
from typing import Protocol

import numpy as np
from PIL import Image


@dataclass(frozen=True)
class ParamSpec:
    low: float
    high: float
    kind: str


@dataclass
class Task:
    task_id: str
    family: str
    params: dict
    seed: int
    scene: dict
    question: str
    answer: list[str]
    image: Image.Image


class TaskFamily(Protocol):
    name: str
    params: dict[str, ParamSpec]
    system_prompt: str

    def sample_scene(self, params: dict, rng: np.random.Generator) -> dict: ...

    def make_question(self, scene: dict, rng: np.random.Generator) -> str: ...

    def answer(self, scene: dict, question: str) -> list[str]: ...

    def render(self, scene: dict, params: dict, rng: np.random.Generator) -> Image.Image: ...

    def validate(self, task: Task) -> list[str]: ...
