import json
from contextlib import contextmanager
from pathlib import Path

LOG = Path("reports/rejections.jsonl")
# shortcut: process-wide, safe only under a caller's lock; use a ContextVar if threads build tasks
quiet = False


@contextmanager
def muted():
    global quiet
    old, quiet = quiet, True
    try:
        yield
    finally:
        quiet = old


def log_rejection(kind: str, task_id: str | None, detail: str, path: Path | None = None) -> None:
    if quiet:
        return
    path = path or LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"kind": kind, "task_id": task_id, "detail": detail}, sort_keys=True)
    if path.exists() and line in path.read_text().splitlines():
        return
    with path.open("a") as f:
        f.write(line + "\n")
