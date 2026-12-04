import asyncio
import json
from pathlib import Path

from ..config import Config
from ..harness.backends import make_backend
from ..harness.cache import SqliteCache
from ..harness.client import Client
from ..harness.types import Mode
from ..rejections import log_rejection
from .templates import Template, copy_check

# The reply has to fit in settings.max_tokens, or the JSON arrives cut off.
SYSTEM = (
    "You study how people word plumbing questions. Read the questions and describe the "
    "phrasing patterns in them. Cover these categories: casual tone, missing context, "
    "pronouns for parts, everyday fixture names and multi-part questions. Describe each "
    "pattern in your own words. Never quote or rewrite a question. Reply with only a JSON "
    'list of objects with the keys "category" and "description", at most 10 objects, each '
    "description one short sentence."
)


def _pages(root: Path) -> list[str]:
    paths = sorted((root / "raw").glob("*.json"))
    if not paths or not (root / "sources.jsonl").is_file():
        raise FileNotFoundError(f"extraction needs raw pages and sources.jsonl under {root}")
    return [json.loads(p.read_text(encoding="utf-8"))["text"] for p in paths]


def _patterns(reply: str) -> list[dict]:
    body = reply.strip()
    if body.startswith("```") and body.endswith("```"):
        body = body[3:-3].removeprefix("json")
    items = json.loads(body)
    if not isinstance(items, list) or not all(
        isinstance(item, dict)
        and isinstance(item.get("category"), str)
        and isinstance(item.get("description"), str)
        for item in items
    ):
        raise ValueError("reply is not a JSON list of {category, description} objects")
    return [{"category": i["category"], "description": i["description"]} for i in items]


def extract_patterns(cfg: Config, mode: Mode, root: Path = Path("phrasing")) -> list[dict]:
    sources = _pages(root)
    client = Client(cfg, make_backend(cfg.models["claude"].provider), SqliteCache(), mode)
    question = "\n\n---\n\n".join(sources)
    reply = asyncio.run(client.ask("claude", "phrasing-extract", b"", question, SYSTEM)).text
    kept = []
    for pattern in _patterns(reply):
        if copy_check([Template("pattern", pattern["description"])], sources):
            log_rejection("phrasing_copy", None, pattern["description"])
        else:
            kept.append(pattern)
    (root / "patterns.json").write_text(
        json.dumps(kept, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return kept
