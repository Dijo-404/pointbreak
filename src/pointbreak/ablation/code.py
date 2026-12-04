import asyncio
import hashlib
import json
import re

from ..config import Config
from ..families.base import Task
from ..families.pipenet.prompt import ANSWER_FORMAT_LINE, FORMAL_QUESTION, SYSTEM_PROMPT
from ..harness.backends import make_backend
from ..harness.cache import SqliteCache
from ..harness.client import Client
from ..harness.parse import parse, score
from ..harness.types import Cache, CacheMiss, Mode, Result
from .sandbox import run_code

FENCE_RE = re.compile(r"^[ \t]*```([^\n]*)\n(.*?)(?:^[ \t]*```|\Z)", re.M | re.S)
PYTHON_TAGS = ("", "python", "py", "python3")
TASK = FORMAL_QUESTION.removesuffix(ANSWER_FORMAT_LINE).strip()


def extract_code(reply: str) -> str:
    for tag, body in FENCE_RE.findall(reply):
        if tag.strip().lower() in PYTHON_TAGS:
            return body
    return reply


def _question(scene: dict) -> str:
    return (
        "Write a Python program, using networkx if useful, that solves this task.\n\n"
        f"Task: {TASK}\n\n"
        "The scene is at /work/scene.json. Reply with one ```python code block. The program "
        "must print a final line in the form `ANSWER: F2, F5` or `ANSWER: NONE`.\n\n"
        f"Scene (JSON):\n{json.dumps(scene, sort_keys=True, indent=2)}"
    )


def _execute(cfg: Config, cache: Cache, task: Task, source: str, mode: Mode) -> str:
    blob = source.encode() + b"\x00" + json.dumps(task.scene, sort_keys=True).encode()
    key = hashlib.sha256(blob).hexdigest()
    hit = cache.get(key)
    if hit is not None:
        return hit.text
    if mode == Mode.replay:
        raise CacheMiss(f"sandbox {task.task_id} {key[:12]}")
    limits = cfg.ablation
    output = run_code(source, task.scene, limits.sandbox_timeout_s, limits.sandbox_memory_mb)
    cache.put(key, "sandbox", task.task_id, output, {})
    return output


async def _run(cfg: Config, tasks: list[Task], mode: Mode) -> list[Result]:
    alias = cfg.ablation.code_model
    cache = SqliteCache()
    client = Client(cfg, make_backend(cfg.models[alias].provider), cache, mode)
    containers = asyncio.Semaphore(cfg.harness.concurrency)

    async def solve(task: Task) -> Result:
        response = await client.ask(alias, task.task_id, b"", _question(task.scene), SYSTEM_PROMPT)
        source = extract_code(response.text)
        async with containers:
            output = await asyncio.to_thread(_execute, cfg, cache, task, source, mode)
        parsed = parse(output)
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

    return await asyncio.gather(*(solve(t) for t in tasks))


def run_arm(cfg: Config, tasks: list[Task], mode: Mode) -> list[Result]:
    alias = cfg.ablation.code_model
    if cfg.models[alias].provider != "openai":
        raise ValueError(f"code model {alias} must use the openai provider")
    if not tasks:
        return []
    return asyncio.run(_run(cfg, tasks, mode))
