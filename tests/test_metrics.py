import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

from pointbreak.checks.metrics import run_metrics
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
ZERO = {
    "calls": 0,
    "cached_calls": 0,
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "usd": 0.0,
    "parse_fail": 0,
}


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return load_config(CONFIG)


def write_cache(rows: list[tuple[str, str | None]]) -> None:
    Path("cache").mkdir()
    with closing(sqlite3.connect("cache/responses.db")) as conn, conn:
        conn.execute(SCHEMA)
        for i, (model, usage) in enumerate(rows):
            conn.execute(
                "INSERT INTO responses VALUES (?, ?, 't', 'r', ?, 'now')", (f"k{i}", model, usage)
            )


def write_calls(alias: str, cached: list[bool], parse_fail: list[bool]) -> None:
    folder = Path("runs") / "main" / alias
    folder.mkdir(parents=True)
    n = len(cached)
    pd.DataFrame(
        {
            "model": [alias] * n,
            "phase": ["sobol"] * n,
            "round": [0] * n,
            "index": range(n),
            "x_pipes": [0.5] * n,
            "x_cross": [0.5] * n,
            "x_degr": [0.5] * n,
            "n_pipes": [28] * n,
            "crossing_rate": [0.3] * n,
            "degradation": [0.5] * n,
            "task_id": [f"t{i}" for i in range(n)],
            "correct": [True] * n,
            "parse_fail": parse_fail,
            "jaccard": [1.0] * n,
            "parsed": [None] * n,
            "cached": cached,
        }
    ).to_parquet(folder / "calls.parquet")


def usage(**fields) -> str:
    return json.dumps(fields)


def test_sums_cache_rows_and_run_file_counts(cfg):
    haiku, luna = cfg.models["haiku"].id, cfg.models["luna"].id
    write_cache(
        [
            (haiku, usage(prompt_tokens=100, completion_tokens=10, cost=0.25)),
            (haiku, usage(prompt_tokens=200, completion_tokens=20, cost=0.5)),
            (haiku, usage(prompt_tokens=5)),
            (haiku, None),
            (luna, usage(completion_tokens=7)),
            ("someone/else", usage(prompt_tokens=999, completion_tokens=999, cost=9.0)),
        ]
    )
    write_calls("haiku", cached=[True, True, False], parse_fail=[False, True, False])

    result = run_metrics(cfg, "main")

    assert result["haiku"] == {
        "calls": 4,
        "cached_calls": 2,
        "prompt_tokens": 305,
        "completion_tokens": 30,
        "usd": 0.75,
        "parse_fail": 1,
    }
    assert result["luna"] == ZERO | {"calls": 1, "completion_tokens": 7}
    assert result["codex"] == ZERO
    assert result["claude"] == ZERO
    assert set(result) == set(cfg.models)


def test_missing_cache_and_run_files_give_zeros_without_creating_a_cache(cfg):
    result = run_metrics(cfg, "main")
    assert result == {alias: ZERO for alias in cfg.models}
    assert not Path("cache").exists()


def test_report_is_written_deterministically(cfg):
    write_cache([(cfg.models["haiku"].id, usage(prompt_tokens=1, cost=0.1))])
    result = run_metrics(cfg, "main")
    first = Path("reports/metrics.json").read_bytes()
    run_metrics(cfg, "main")
    assert Path("reports/metrics.json").read_bytes() == first
    assert first.decode() == json.dumps(result, indent=2, sort_keys=True) + "\n"
    assert "total" not in result


def test_cache_is_opened_read_only(cfg, monkeypatch):
    write_cache([])
    seen = []
    connect = sqlite3.connect

    def spy(target, *args, **kwargs):
        seen.append((str(target), kwargs.get("uri")))
        return connect(target, *args, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", spy)
    run_metrics(cfg, "main")
    assert len(seen) == 1
    assert seen[0][0].endswith("responses.db?mode=ro") and seen[0][1] is True
