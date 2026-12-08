import json
from pathlib import Path

from .. import families
from ..config import Config
from .solver import reference

REPORT = Path("reports") / "answer_check.json"


def _independent(scene: dict) -> list[str] | None:
    try:
        return reference(scene)
    except (KeyError, TypeError):
        return None


def answer_check(cfg: Config, benchmark: Path) -> dict:
    family = families.load_family(cfg)
    checked = 0
    mismatches = []
    independent = []
    for path in sorted(benchmark.glob("**/task.json")):
        record = json.loads(path.read_text())
        checked += 1
        if sorted(family.answer(record["scene"], record["question"])) != record["answer"]:
            mismatches.append(record["task_id"])
        if _independent(record["scene"]) != record["answer"]:
            independent.append(record["task_id"])
    result = {
        "ok": not mismatches and not independent,
        "checked": checked,
        "mismatches": mismatches,
        "independent": {"checked": checked, "mismatches": independent, "ok": not independent},
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    failed = list(dict.fromkeys(mismatches + independent))
    if failed:
        raise RuntimeError(f"{len(failed)} answer mismatches, first {failed[0]}")
    return result
