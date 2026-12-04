import asyncio
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..build import build_task
from ..config import Config
from ..emit.load import frontier_set
from ..families import load_family
from ..families.base import Task, TaskFamily
from ..families.pipenet.prompt import FORMAL_QUESTION, SYSTEM_PROMPT
from ..harness.backends import make_backend
from ..harness.cache import SqliteCache
from ..harness.client import Client
from ..harness.image import prepare
from ..harness.parse import parse, score
from ..harness.types import Mode
from ..seeds import task_seed
from .names import assign_names
from .paired import paired_test
from .templates import Template, fill, load_templates

BENCHMARK = Path("benchmark/v1")
REPORT = Path("reports/phrasing.json")


@dataclass(frozen=True)
class Pair:
    task_id: str
    answer: list[str]
    png: bytes
    template_id: str
    casual: str


def _records(benchmark: Path) -> dict[str, dict]:
    paths = [*benchmark.glob("frontier/*/task.json"), *benchmark.glob("frontier/*/twin/task.json")]
    records = (json.loads(p.read_text(encoding="utf-8")) for p in paths)
    return {r["task_id"]: r for r in records}


def _pair(
    cfg: Config, family: TaskFamily, task: Task, record: dict, templates: list[Template]
) -> Pair:
    x = tuple(record["x"])
    named = build_task(
        family,
        x,
        record["index"],
        cfg.global_seed,
        flip=record.get("flip"),
        name_fixtures=lambda scene: assign_names(
            sorted(scene["fixtures"]), np.random.default_rng(record["seed"])
        ),
    )
    if (named.task_id, named.seed, named.answer) != (task.task_id, record["seed"], task.answer):
        raise ValueError(f"task {task.task_id} did not rebuild from its record")
    rng = np.random.default_rng(task_seed("phrasing", x, record["index"], cfg.global_seed))
    template = templates[rng.integers(len(templates))]
    return Pair(
        task_id=task.task_id,
        answer=task.answer,
        png=prepare(named.image, cfg.settings.image_long_side),
        template_id=template.id,
        casual=fill(template, named.scene, rng),
    )


async def _correct(client: Client, alias: str, pairs: list[Pair]) -> tuple[list[bool], list[bool]]:
    replies = await asyncio.gather(
        *(
            client.ask(alias, p.task_id, p.png, question, SYSTEM_PROMPT)
            for p in pairs
            for question in (FORMAL_QUESTION, p.casual)
        )
    )
    answers = [p.answer for p in pairs for _ in range(2)]
    correct = [score(parse(r.text), a)[0] for r, a in zip(replies, answers, strict=True)]
    return correct[0::2], correct[1::2]


def _summary(pairs: list[Pair], formal: list[bool], casual: list[bool]) -> dict:
    overall = paired_test(formal, casual)
    per_template = {}
    for template_id in sorted({p.template_id for p in pairs}):
        keep = [i for i, p in enumerate(pairs) if p.template_id == template_id]
        subset = paired_test([formal[i] for i in keep], [casual[i] for i in keep])
        per_template[template_id] = subset | {"exploratory": True}
    keys = ("formal", "casual", "gap", "ci95", "p_value")
    return {k: overall[k] for k in keys} | {"per_template": per_template}


def run_phrasing(cfg: Config, run: str, mode: Mode) -> dict:
    family = load_family(cfg)
    tasks = frontier_set(BENCHMARK, family, cfg.phrasing.tasks)
    records = _records(BENCHMARK)
    templates = load_templates()
    pairs = [_pair(cfg, family, t, records[t.task_id], templates) for t in tasks]
    cache = SqliteCache()
    result = {}
    for alias in cfg.vision_models():
        client = Client(cfg, make_backend(cfg.models[alias].provider), cache, mode)
        formal, casual = asyncio.run(_correct(client, alias, pairs))
        result[alias] = _summary(pairs, formal, casual)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
