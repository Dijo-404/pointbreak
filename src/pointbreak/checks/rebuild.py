import json
from pathlib import Path

from .. import families, io
from ..build import build_task
from ..config import Config
from ..search import acquire

REBUILD_INDEX = 5000
REPORT = Path("reports") / "rebuild_check.json"


def rebuild_points(cfg: Config, n: int) -> list[tuple[int, tuple[float, ...]]]:
    points = acquire.initial_points(n, cfg.global_seed)
    return [(REBUILD_INDEX + i, tuple(float(v) for v in point)) for i, point in enumerate(points)]


def _hashes(family, x: tuple[float, ...], index: int, cfg: Config) -> tuple[str, str, str]:
    task = build_task(family, x, index, cfg.global_seed)
    record = json.dumps(io.task_record(task), indent=2, sort_keys=True) + "\n"
    return task.task_id, io.sha256(io.png_bytes(task.image)), io.sha256(record.encode("utf-8"))


def rebuild_check(cfg: Config, n: int) -> dict:
    family = families.load_family(cfg)
    tasks = []
    for index, x in rebuild_points(cfg, n):
        first = _hashes(family, x, index, cfg)
        second = _hashes(family, x, index, cfg)
        tasks.append(
            {
                "task_id": first[0],
                "image_sha256": first[1],
                "json_sha256": first[2],
                "match": first[1:] == second[1:],
            }
        )
    result = {"ok": all(t["match"] for t in tasks), "n": n, "tasks": tasks}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
