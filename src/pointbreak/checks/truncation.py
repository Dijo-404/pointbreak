import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from ..config import Config

CACHE = Path("cache/responses.db")
REPORT = Path("reports/truncation.json")


def _cache_rows(model_id: str) -> pd.DataFrame:
    if not CACHE.exists():
        return pd.DataFrame(columns=["task_id", "response", "usage_json"])
    uri = f"{CACHE.resolve().as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        rows = pd.read_sql_query(
            "SELECT task_id, response, usage_json FROM responses "
            "WHERE model = ? ORDER BY created_at, key",
            conn,
            params=(model_id,),
        )
    # The blind baseline re-asks some task ids later with a blank image; the search call came first.
    return rows.drop_duplicates("task_id", keep="first")


def _median(tokens: pd.Series) -> float | None:
    return float(tokens.median()) if len(tokens) else None


def _entry(calls: pd.DataFrame, cache: pd.DataFrame, cap: int) -> dict:
    merged = calls[["task_id", "parse_fail"]].merge(cache, on="task_id")
    tokens = merged["usage_json"].map(
        lambda raw: json.loads(raw or "{}").get("completion_tokens", 0)
    )
    failed = merged["parse_fail"].astype(bool)
    return {
        "calls": len(calls),
        "matched": len(merged),
        "parse_fail": int(failed.sum()),
        "parse_fail_at_cap": int((failed & (tokens >= cap)).sum()),
        "empty_responses": int((merged["response"].str.strip() == "").sum()),
        "median_tokens_fail": _median(tokens[failed]),
        "median_tokens_pass": _median(tokens[~failed]),
        "max_tokens": cap,
    }


def run_truncation(cfg: Config, run: str) -> dict:
    result = {}
    for alias, model in cfg.models.items():
        path = Path("runs") / run / alias / "calls.parquet"
        if path.exists():
            calls = pd.read_parquet(path, columns=["task_id", "parse_fail"])
            result[alias] = _entry(calls, _cache_rows(model.id), cfg.settings.max_tokens)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
