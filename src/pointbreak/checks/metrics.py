import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from ..config import Config

CACHE = Path("cache/responses.db")
REPORT = Path("reports/metrics.json")


def _cache_rows() -> list[tuple[str, str | None]]:
    if not CACHE.exists():
        return []
    uri = f"{CACHE.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        return conn.execute("SELECT model, usage_json FROM responses").fetchall()


def run_metrics(cfg: Config, run: str) -> dict:
    rows = _cache_rows()
    result = {}
    for alias, model in cfg.models.items():
        usage = [json.loads(raw or "{}") for model_id, raw in rows if model_id == model.id]
        entry = {
            "calls": len(usage),
            "cached_calls": 0,
            "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
            "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
            "usd": math.fsum(u.get("cost", 0.0) for u in usage),
            "parse_fail": 0,
        }
        path = Path("runs") / run / alias / "calls.parquet"
        if path.exists():
            calls = pd.read_parquet(path, columns=["cached", "parse_fail"])
            entry["cached_calls"] = int(calls["cached"].sum())
            entry["parse_fail"] = int(calls["parse_fail"].sum())
        result[alias] = entry
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
