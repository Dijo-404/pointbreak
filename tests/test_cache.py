import sqlite3
from datetime import datetime

from pointbreak.harness.cache import SqliteCache, cache_key


def test_construction_creates_dirs_file_and_table(tmp_path):
    path = tmp_path / "nested" / "dir" / "responses.db"
    SqliteCache(path)
    assert path.is_file()
    with sqlite3.connect(path) as conn:
        columns = [row[1] for row in conn.execute("PRAGMA table_info(responses)")]
    assert columns == ["key", "model", "task_id", "response", "usage_json", "created_at"]


def test_reopening_keeps_existing_rows(tmp_path):
    path = tmp_path / "responses.db"
    SqliteCache(path).put("k", "m", "t", "ANSWER: 1", {"prompt_tokens": 3})
    reopened = SqliteCache(path)
    assert reopened.get("k").text == "ANSWER: 1"


def test_put_then_get_round_trips(tmp_path):
    cache = SqliteCache(tmp_path / "responses.db")
    usage = {"prompt_tokens": 12, "completion_tokens": 4, "usd": 0.01}
    cache.put("key-1", "model-a", "task-1", "  raw text\n", usage)
    hit = cache.get("key-1")
    assert hit.text == "  raw text\n"
    assert hit.usage == usage
    assert hit.cached is True
    assert hit.key == "key-1"


def test_get_unknown_key_returns_none(tmp_path):
    cache = SqliteCache(tmp_path / "responses.db")
    assert cache.get("missing") is None


def test_second_put_does_not_overwrite(tmp_path):
    cache = SqliteCache(tmp_path / "responses.db")
    cache.put("key", "m", "t", "first", {"usd": 1})
    cache.put("key", "m", "t", "second", {"usd": 2})
    hit = cache.get("key")
    assert hit.text == "first"
    assert hit.usage == {"usd": 1}


def test_created_at_is_utc_iso_timestamp(tmp_path):
    path = tmp_path / "responses.db"
    SqliteCache(path).put("key", "m", "t", "x", {})
    with sqlite3.connect(path) as conn:
        (created_at,) = conn.execute("SELECT created_at FROM responses").fetchone()
    parsed = datetime.fromisoformat(created_at)
    assert parsed.utcoffset() is not None
    assert parsed.utcoffset().total_seconds() == 0


def test_usage_is_stored_as_sorted_json(tmp_path):
    path = tmp_path / "responses.db"
    SqliteCache(path).put("key", "m", "t", "x", {"usd": 0.5, "completion_tokens": 2})
    with sqlite3.connect(path) as conn:
        (usage_json,) = conn.execute("SELECT usage_json FROM responses").fetchone()
    assert usage_json == '{"completion_tokens": 2, "usd": 0.5}'


def test_null_usage_reads_back_as_empty_dict(tmp_path):
    path = tmp_path / "responses.db"
    cache = SqliteCache(path)
    with sqlite3.connect(path) as conn:
        conn.execute(
            "INSERT INTO responses VALUES ('k', 'm', 't', 'x', NULL, '2026-01-01T00:00:00+00:00')"
        )
    assert cache.get("k").usage == {}


def test_two_instances_share_one_file(tmp_path):
    path = tmp_path / "responses.db"
    writer = SqliteCache(path)
    reader = SqliteCache(path)
    writer.put("shared", "m", "t", "from writer", {"usd": 0.1})
    assert reader.get("shared").text == "from writer"


def test_cache_key_changes_with_each_input():
    base = dict(
        model="m",
        settings={"temperature": 0},
        prompt_version="v1",
        image_png=b"png",
        question="q",
    )
    key = cache_key(**base)
    assert key == cache_key(**base)
    variants = [
        {"model": "other"},
        {"settings": {"temperature": 1}},
        {"prompt_version": "v2"},
        {"image_png": b"other"},
        {"question": "other"},
    ]
    for change in variants:
        assert cache_key(**{**base, **change}) != key
