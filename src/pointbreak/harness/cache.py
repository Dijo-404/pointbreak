import hashlib
import json
from pathlib import Path

from .types import Response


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
        raise NotImplementedError

    def get(self, key: str) -> Response | None:
        raise NotImplementedError

    def put(self, key: str, model: str, task_id: str, response: str, usage: dict) -> None:
        raise NotImplementedError
