from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class Template:
    id: str
    text: str


def load_templates(path: Path = Path("phrasing/templates.json")) -> list[Template]:
    raise NotImplementedError


def fill(template: Template, scene: dict, rng: np.random.Generator) -> str:
    raise NotImplementedError


def copy_check(templates: list[Template], sources: list[str], n: int = 6) -> list[str]:
    raise NotImplementedError
