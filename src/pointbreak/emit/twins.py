from ..build import build_task
from ..families.base import TaskFamily


def find_flip(
    family: TaskFamily, x: tuple[float, ...], index: int, global_seed: int
) -> str | None:
    base = build_task(family, x, index, global_seed)
    expected = sorted(base.answer)
    for valve in base.scene["valves"]:
        twin = build_task(family, x, index, global_seed, flip=valve["label"])
        if sorted(twin.answer) != expected:
            return valve["label"]
    return None
