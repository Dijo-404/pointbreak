import json
from pathlib import Path

LOG = Path("reports/rejections.jsonl")


def log_rejection(kind: str, task_id: str | None, detail: str, path: Path = LOG) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    row = {"kind": kind, "task_id": task_id, "detail": detail}
    with path.open("a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
