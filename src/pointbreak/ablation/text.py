from ..config import Config
from ..families.base import Task
from ..harness.types import Mode, Result


def run_arm(cfg: Config, tasks: list[Task], alias: str, mode: Mode) -> list[Result]:
    raise NotImplementedError
