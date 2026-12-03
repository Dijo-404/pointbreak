from dataclasses import dataclass

from ..families.base import Task


@dataclass
class Entry:
    task: Task
    tier: str
    x: tuple[float, ...]
    index: int
    p_hat: dict[str, float]
    twin: Task | None = None
    flip: str | None = None
