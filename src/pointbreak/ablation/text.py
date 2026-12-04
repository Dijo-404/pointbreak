import asyncio
import json

from ..config import Config
from ..families.base import Task
from ..families.pipenet.prompt import FORMAL_QUESTION, SYSTEM_PROMPT
from ..harness.backends import make_backend
from ..harness.cache import SqliteCache
from ..harness.client import Client
from ..harness.parse import parse, score
from ..harness.types import Mode, Response, Result


def _question(scene: dict) -> str:
    return f"Scene (JSON):\n{json.dumps(scene, sort_keys=True, indent=2)}\n\n{FORMAL_QUESTION}"


def _result(task: Task, alias: str, response: Response) -> Result:
    parsed = parse(response.text)
    correct, jaccard = score(parsed, task.answer)
    return Result(
        task_id=task.task_id,
        model=alias,
        correct=correct,
        parsed=parsed,
        parse_fail=parsed is None,
        jaccard=jaccard,
        response=response.text,
        cached=response.cached,
    )


async def _ask_all(client: Client, tasks: list[Task], alias: str) -> list[Response]:
    return await asyncio.gather(
        *(client.ask(alias, t.task_id, b"", _question(t.scene), SYSTEM_PROMPT) for t in tasks)
    )


def run_arm(cfg: Config, tasks: list[Task], alias: str, mode: Mode) -> list[Result]:
    if not tasks:
        return []
    client = Client(cfg, make_backend(cfg.models[alias].provider), SqliteCache(), mode)
    responses = asyncio.run(_ask_all(client, tasks, alias))
    return [_result(task, alias, r) for task, r in zip(tasks, responses, strict=True)]
