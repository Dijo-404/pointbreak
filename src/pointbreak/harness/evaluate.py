from ..config import Config
from ..families.base import Task
from .client import Client
from .types import Evaluator, Mode, Result


async def evaluate_tasks(
    client: Client, cfg: Config, alias: str, tasks: list[Task], system: str, blind: bool = False
) -> list[Result]:
    raise NotImplementedError


def make_evaluator(cfg: Config, alias: str, mode: Mode, blind: bool = False) -> Evaluator:
    raise NotImplementedError
