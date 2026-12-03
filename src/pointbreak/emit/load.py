from pathlib import Path

from ..families.base import Task, TaskFamily


def load_benchmark(path: Path, family: TaskFamily) -> list[Task]:
    raise NotImplementedError


def frontier_set(path: Path, family: TaskFamily, n: int) -> list[Task]:
    raise NotImplementedError
