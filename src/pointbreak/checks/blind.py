import json
from pathlib import Path

from .. import families
from ..build import build_task
from ..config import Config
from ..harness.evaluate import make_evaluator
from ..harness.types import Mode
from ..search import acquire

REPORT = Path("reports") / "blind_baseline.json"


def merge_report(path: Path, entries: dict) -> None:
    report = json.loads(path.read_text()) if path.exists() else {}
    report.update(entries)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def blind_baseline(cfg: Config, alias: str, mode: Mode) -> dict:
    family = families.load_family(cfg)
    points = acquire.initial_points(cfg.search.round0_points, cfg.global_seed)
    tasks = [
        build_task(family, tuple(float(v) for v in points[i]), i, cfg.global_seed)
        for i in range(cfg.validators.blind_tasks)
    ]
    results = make_evaluator(cfg, alias, mode, blind=True)(tasks)
    accuracy = sum(r.correct for r in results) / len(results)
    entry = {
        "n": len(results),
        "accuracy": accuracy,
        "flagged": accuracy > cfg.validators.blind_max,
    }
    merge_report(REPORT, {alias: entry})
    return entry
