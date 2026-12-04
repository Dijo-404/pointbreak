import asyncio
import json
import re
from pathlib import Path

import pandas as pd

from ..build import build_task
from ..config import Config
from ..families.pipenet import PipeNet
from ..harness.backends import make_backend
from ..harness.cache import SqliteCache
from ..harness.client import Client
from ..harness.image import prepare
from ..harness.types import Mode
from ..rejections import log_rejection
from .classify import CLASSES

REPORT = Path("reports/attribution.json")
SUMMARIES = Path("reports/attribution_summaries.json")
CHECKLIST = Path("reports/summary_check.md")
LIMIT = 10

SYSTEM = (
    "You review the reasoning of vision models that answered pipe network questions wrongly. "
    "All the examples you get share one failure class. Describe the common mistake in plain "
    "words. Do not list task ids and do not quote the examples."
)

DESCRIPTIONS = {
    "crossing_as_joint": "the model treated a pipe crossing as a joint between the pipes",
    "valve_ignored": "the model answered as if every valve were open",
    "valve_misread": "the model read one valve in the wrong state",
    "label_error": "the model got exactly one fixture label wrong",
    "other": "the wrong answer fits none of the simple error patterns",
}


def _text_alias(cfg: Config) -> str:
    for alias, model in cfg.models.items():
        if model.provider == "anthropic":
            return alias
    raise ValueError("config.yaml models needs an entry with provider: anthropic")


def _sentences(text: str) -> int:
    return len([s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s])


def _question(name: str, examples: list[dict]) -> str:
    responses = "\n\n---\n\n".join(e["response"] for e in examples)
    return (
        f"Failure class: {name}, meaning {DESCRIPTIONS[name]}.\n\n"
        f"Example responses:\n\n{responses}\n\n"
        "Summarize the shared mistake in exactly three sentences."
    )


def summarize(cfg: Config, examples: dict[str, list[dict]], mode: Mode) -> dict[str, str]:
    alias = _text_alias(cfg)
    client = Client(cfg, make_backend("anthropic"), SqliteCache(), mode)
    names = [name for name in CLASSES if examples.get(name)]

    async def ask_all():
        return await asyncio.gather(
            *(
                client.ask(alias, f"summary:{n}", b"", _question(n, examples[n][:LIMIT]), SYSTEM)
                for n in names
            )
        )

    summaries = {}
    for name, response in zip(names, asyncio.run(ask_all()), strict=True):
        if _sentences(response.text) != 3:
            log_rejection("summary_length", None, f"{name}: {response.text}")
        summaries[name] = response.text
    return summaries


def _pairs(cfg: Config) -> dict[str, list[tuple[str, str]]]:
    report = json.loads(REPORT.read_text())
    pairs = {}
    for name in CLASSES:
        found = [
            (alias, task_id)
            for alias in cfg.vision_models()
            for task_id in report.get(alias, {}).get(name, {}).get("task_ids", [])
        ]
        if found:
            pairs[name] = found[:LIMIT]
    return pairs


async def _examples(cfg: Config, run: str, mode: Mode, pairs: dict) -> dict[str, list[dict]]:
    family = PipeNet(cfg.params)
    cache = SqliteCache()
    aliases = dict.fromkeys(alias for kept in pairs.values() for alias, _ in kept)
    clients = {a: Client(cfg, make_backend(cfg.models[a].provider), cache, mode) for a in aliases}
    calls = {a: pd.read_parquet(Path("runs") / run / a / "calls.parquet") for a in aliases}

    async def example(alias: str, task_id: str) -> dict:
        frame = calls[alias]
        rows = frame[frame["task_id"] == task_id]
        if rows.empty:
            raise ValueError(f"{alias} run {run}: task {task_id} missing from calls.parquet")
        row = rows.iloc[0]
        x = (float(row["x_pipes"]), float(row["x_cross"]), float(row["x_degr"]))
        task = build_task(family, x, int(row["index"]), cfg.global_seed)
        if task.task_id != task_id:
            raise ValueError(f"task {task_id} rebuilt as {task.task_id}")
        png = prepare(task.image, cfg.settings.image_long_side)
        response = await clients[alias].ask(
            alias, task_id, png, task.question, family.system_prompt
        )
        return {"task_id": task_id, "response": response.text}

    return {
        name: list(await asyncio.gather(*(example(a, t) for a, t in kept)))
        for name, kept in pairs.items()
    }


def run_summaries(cfg: Config, run: str, mode: Mode) -> dict:
    _text_alias(cfg)
    examples = asyncio.run(_examples(cfg, run, mode, _pairs(cfg)))
    summaries = summarize(cfg, examples, mode)
    ids = {name: [e["task_id"] for e in examples[name][:LIMIT]] for name in summaries}
    report = {
        name: {"summary": text, "model_written": True, "examples": ids[name]}
        for name, text in summaries.items()
    }
    SUMMARIES.parent.mkdir(parents=True, exist_ok=True)
    SUMMARIES.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    lines = ["# Summary check", ""]
    for name, text in summaries.items():
        lines += [f"## {name}", "", text, ""]
        lines += [f"- [ ] task {task_id} matches the image" for task_id in ids[name]]
        lines.append("")
    CHECKLIST.write_text("\n".join(lines))
    return summaries
