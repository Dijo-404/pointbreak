import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from .types import Response

SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
  key          TEXT PRIMARY KEY,
  model        TEXT NOT NULL,
  task_id      TEXT NOT NULL,
  response     TEXT NOT NULL,
  usage_json   TEXT,
  created_at   TEXT NOT NULL
)
"""


def cache_key(
    model: str, settings: dict, prompt_version: str, image_png: bytes, question: str
) -> str:
    h = hashlib.sha256()
    parts = (
        model,
        json.dumps(settings, sort_keys=True),
        prompt_version,
        hashlib.sha256(image_png).hexdigest(),
        question,
    )
    for part in parts:
        h.update(part.encode())
        h.update(b"\x00")
    return h.hexdigest()


class SqliteCache:
    def __init__(self, path: Path = Path("cache/responses.db")):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._execute(SCHEMA)

    def _execute(self, sql: str, args: tuple = ()) -> list[tuple]:
        # Fresh connection per call: sqlite handles must not cross processes or threads.
        with closing(sqlite3.connect(self.path, timeout=30)) as conn, conn:
            return conn.execute(sql, args).fetchall()

    def get(self, key: str) -> Response | None:
        rows = self._execute("SELECT response, usage_json FROM responses WHERE key = ?", (key,))
        if not rows:
            return None
        text, usage_json = rows[0]
        usage = json.loads(usage_json) if usage_json is not None else {}
        return Response(text=text, usage=usage, cached=True, key=key)

    def put(self, key: str, model: str, task_id: str, response: str, usage: dict) -> None:
        self._execute(
            "INSERT OR IGNORE INTO responses "
            "(key, model, task_id, response, usage_json, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                key,
                model,
                task_id,
                response,
                json.dumps(usage, sort_keys=True),
                datetime.now(UTC).isoformat(),
            ),
        )
