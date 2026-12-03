import json
from pathlib import Path

from .. import families
from ..config import Config

REPORT = Path("reports") / "answer_check.json"


def answer_check(cfg: Config, benchmark: Path) -> dict:
    family = families.load_family(cfg)
    checked = 0
    mismatches = []
    for path in sorted(benchmark.glob("**/task.json")):
        record = json.loads(path.read_text())
        checked += 1
        if sorted(family.answer(record["scene"], record["question"])) != sorted(record["answer"]):
            mismatches.append(record["task_id"])
    result = {"ok": not mismatches, "checked": checked, "mismatches": mismatches}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    if mismatches:
        raise RuntimeError(f"{len(mismatches)} answer mismatches, first {mismatches[0]}")
    return result
