import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

from pointbreak.checks.truncation import run_truncation
from pointbreak.config import load_config

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
SCHEMA = """
CREATE TABLE responses (
  key          TEXT PRIMARY KEY,
  model        TEXT NOT NULL,
  task_id      TEXT NOT NULL,
  response     TEXT NOT NULL,
  usage_json   TEXT,
  created_at   TEXT NOT NULL
)
"""


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return load_config(CONFIG)


def write_cache(model: str, rows: list[tuple[str, str, int, str]]) -> None:
    Path("cache").mkdir()
    with closing(sqlite3.connect("cache/responses.db")) as conn, conn:
        conn.execute(SCHEMA)
        for i, (task_id, response, tokens, created) in enumerate(rows):
            usage = json.dumps({"completion_tokens": tokens})
            conn.execute(
                "INSERT INTO responses VALUES (?, ?, ?, ?, ?, ?)",
                (f"k{i}", model, task_id, response, usage, created),
            )


def write_calls(alias: str, parse_fail: dict[str, bool]) -> None:
    folder = Path("runs") / "main" / alias
    folder.mkdir(parents=True)
    pd.DataFrame({"task_id": list(parse_fail), "parse_fail": list(parse_fail.values())}).to_parquet(
        folder / "calls.parquet"
    )


def test_counts_failures_at_cap_empty_and_medians(cfg):
    cap = cfg.settings.max_tokens
    write_cache(
        cfg.models["luna"].id,
        [
            ("a", "", cap, "1"),
            ("b", "cut off", cap, "1"),
            ("c", "<answer>", 1000, "1"),
            ("d", "<answer>", 3000, "1"),
            ("d", "blank image", 10, "2"),
            ("orphan", "x", 5, "1"),
        ],
    )
    write_calls("luna", {"a": True, "b": True, "c": False, "d": False, "missing": False})

    result = run_truncation(cfg, "main")

    assert result == {
        "luna": {
            "calls": 5,
            "matched": 4,
            "parse_fail": 2,
            "parse_fail_at_cap": 2,
            "empty_responses": 1,
            "median_tokens_fail": float(cap),
            "median_tokens_pass": 2000.0,
            "max_tokens": cap,
        }
    }
    assert json.loads(Path("reports/truncation.json").read_text()) == result


def test_no_failures_gives_null_median(cfg):
    write_cache(cfg.models["haiku"].id, [("a", "ok", 10, "1")])
    write_calls("haiku", {"a": False})

    entry = run_truncation(cfg, "main")["haiku"]

    assert entry["parse_fail"] == 0
    assert entry["median_tokens_fail"] is None
    assert entry["median_tokens_pass"] == 10.0


def test_missing_cache_and_runs_write_empty_report(cfg):
    assert run_truncation(cfg, "main") == {}
    assert json.loads(Path("reports/truncation.json").read_text()) == {}
