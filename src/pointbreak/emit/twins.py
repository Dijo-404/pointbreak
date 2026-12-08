from PIL import Image

from ..build import build_task
from ..families.base import Task, TaskFamily

BLANK = Image.new("RGB", (1, 1))


class Headless:
    def __init__(self, family: TaskFamily):
        self._family = family

    def __getattr__(self, name: str):
        return getattr(self._family, name)

    def render(self, scene: dict, params: dict, rng) -> Image.Image:
        return BLANK


def reach(task: Task) -> float:
    fixtures = len(task.scene["fixtures"])
    return len(task.answer) / fixtures if fixtures else 0.0


def find_flip(
    family: TaskFamily,
    x: tuple[float, ...],
    index: int,
    global_seed: int,
    strategy: str = "first",
    band: tuple[float, float] | None = None,
) -> str | None:
    family = Headless(family)
    base = build_task(family, x, index, global_seed)
    if strategy == "first":
        expected = sorted(base.answer)
        for valve in base.scene["valves"]:
            twin = build_task(family, x, index, global_seed, flip=valve["label"])
            if sorted(twin.answer) != expected:
                return valve["label"]
        return None
    if strategy == "matched" and band is not None:
        return _matched(family, base, x, index, global_seed, band)
    raise ValueError(f"unknown twin strategy {strategy!r} or missing reach band")


def _matched(
    family: TaskFamily,
    base: Task,
    x: tuple[float, ...],
    index: int,
    global_seed: int,
    band: tuple[float, float],
) -> str | None:
    low, high = band
    base_reach = reach(base)
    if not low <= base_reach <= high:
        return None
    ranked = []
    for valve in base.scene["valves"]:
        label = valve["label"]
        twin = build_task(family, x, index, global_seed, flip=label)
        changed = set(twin.answer) ^ set(base.answer)
        twin_reach = reach(twin)
        if changed and low <= twin_reach <= high:
            ranked.append(((abs(twin_reach - base_reach), len(changed), len(label), label), label))
    return min(ranked)[1] if ranked else None
