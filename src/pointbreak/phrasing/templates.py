import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..families.pipenet.prompt import ANSWER_FORMAT_LINE


@dataclass(frozen=True)
class Template:
    id: str
    text: str


def load_templates(path: Path = Path("phrasing/templates.json")) -> list[Template]:
    return [Template(**entry) for entry in json.loads(Path(path).read_text(encoding="utf-8"))]


def fill(template: Template, scene: dict, rng: np.random.Generator) -> str:
    valves = sorted(v["label"] for v in scene.get("valves", []))
    names = sorted(scene.get("names", {}).items())
    if not valves or not names:
        raise ValueError("a filled template needs at least one valve and one fixture name")
    valve = valves[rng.integers(len(valves))]
    label, fixture = names[rng.integers(len(names))]
    name = f"{label} ({fixture})"
    text = template.text.replace("{valve}", valve).replace("{fixture_name}", name)
    return f"{text} {ANSWER_FORMAT_LINE}"


def _grams(text: str, n: int) -> set[tuple[str, ...]]:
    words = "".join(c if c.isalnum() else " " for c in text.lower()).split()
    return {tuple(words[i : i + n]) for i in range(len(words) - n + 1)}


def copy_check(templates: list[Template], sources: list[str], n: int = 6) -> list[str]:
    seen = set().union(*(_grams(source, n) for source in sources))
    return [t.id for t in templates if _grams(t.text, n) & seen]
