import json
from pathlib import Path

LOG = Path("reports/rejections.jsonl")


def log_rejection(kind: str, task_id: str | None, detail: str, path: Path = LOG) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"kind": kind, "task_id": task_id, "detail": detail}, sort_keys=True)
    if path.exists() and line in path.read_text().splitlines():
        return
    with path.open("a") as f:
        f.write(line + "\n")
