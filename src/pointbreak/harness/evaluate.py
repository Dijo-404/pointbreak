import asyncio

from ..config import Config
from ..families import load_family
from ..families.base import Task
from .backends import make_backend
from .cache import SqliteCache
from .client import Client
from .image import blank_like, prepare
from .parse import parse, score
from .types import Evaluator, Mode, Result


async def evaluate_tasks(
    client: Client, cfg: Config, alias: str, tasks: list[Task], system: str, blind: bool = False
) -> list[Result]:
    pngs = [
        prepare(blank_like(t.image) if blind else t.image, cfg.settings.image_long_side)
        for t in tasks
    ]
    responses = await asyncio.gather(
        *(
            client.ask(alias, t.task_id, png, t.question, system)
            for t, png in zip(tasks, pngs, strict=True)
        )
    )
    results = []
    for task, response in zip(tasks, responses, strict=True):
        parsed = parse(response.text)
        correct, jaccard = score(parsed, task.answer)
        results.append(
            Result(
                task_id=task.task_id,
                model=alias,
                correct=correct,
                parsed=parsed,
                parse_fail=parsed is None,
                jaccard=jaccard,
                response=response.text,
                cached=response.cached,
            )
        )
    return results


def make_evaluator(cfg: Config, alias: str, mode: Mode, blind: bool = False) -> Evaluator:
    backend = make_backend(cfg.models[alias].provider)
    client = Client(cfg, backend, SqliteCache(), mode)
    system = load_family(cfg).system_prompt

    def evaluator(tasks: list[Task]) -> list[Result]:
        return asyncio.run(evaluate_tasks(client, cfg, alias, tasks, system, blind))

    return evaluator
