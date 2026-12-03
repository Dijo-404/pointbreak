from pathlib import Path

from ..families.base import Task, TaskFamily


def load_benchmark(path: Path, family: TaskFamily) -> list[Task]:
    raise NotImplementedError
