import hashlib
import json
from collections.abc import Callable

import numpy as np

from .families.base import ParamSpec, Task, TaskFamily
from .seeds import task_seed


def decode(x: tuple[float, ...], specs: dict[str, ParamSpec]) -> dict:
    params = {}
    for v, (name, spec) in zip(x, specs.items(), strict=True):
        value = spec.low + v * (spec.high - spec.low)
        params[name] = int(round(value)) if spec.kind == "int" else float(value)
    return params


def encode(params: dict, specs: dict[str, ParamSpec]) -> tuple[float, ...]:
    return tuple((params[n] - s.low) / (s.high - s.low) for n, s in specs.items())


def task_id(family: str, params: dict, index: int, global_seed: int, flip: str | None) -> str:
    key = json.dumps([family, params, index, global_seed, flip], sort_keys=True)
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def build_task(
    family: TaskFamily,
    x: tuple[float, ...],
    index: int,
    global_seed: int,
    flip: str | None = None,
    name_fixtures: Callable[[dict], dict[str, str]] | None = None,
) -> Task:
    params = decode(x, family.params)
    seed = task_seed(family.name, x, index, global_seed)
    rng = np.random.default_rng(seed)
    scene = family.sample_scene(params, rng)
    question = family.make_question(scene, rng)
    if name_fixtures is not None:
        scene["names"] = name_fixtures(scene)
    if flip is not None:
        for valve in scene["valves"]:
            if valve["label"] == flip:
                valve["closed"] = not valve["closed"]
    answer = family.answer(scene, question)
    image = family.render(scene, params, rng)
    return Task(
        task_id=task_id(family.name, params, index, global_seed, flip),
        family=family.name,
        params=params,
        seed=seed,
        scene=scene,
        question=question,
        answer=answer,
        image=image,
    )
