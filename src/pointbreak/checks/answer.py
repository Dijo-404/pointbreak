import json
from pathlib import Path

from .. import families
from ..config import Config
from .solver import PARTIAL_NOTE, agrees

REPORT = Path("reports") / "answer_check.json"
EXTRA_VERSIONS = ("v1.1", "v1-extra")


def _independent(record: dict) -> tuple[bool, bool]:
    try:
        return agrees(record)
    except Exception:
        return False, True


def _family(family, record: dict) -> bool:
    try:
        return sorted(family.answer(record["scene"], record["question"])) == record["answer"]
    except Exception:
        return False


def _check(family, benchmark: Path) -> dict:
    checked = 0
    mismatches = []
    independent = []
    partial = []
    for path in sorted(benchmark.glob("**/task.json")):
        record = json.loads(path.read_text())
        checked += 1
        if not _family(family, record):
            mismatches.append(record["task_id"])
        agree, exact = _independent(record)
        if not agree:
            independent.append(record["task_id"])
        if not exact:
            partial.append(record["task_id"])
    block = {"checked": checked, "mismatches": independent, "ok": checked > 0 and not independent}
    if partial:
        block.update(partial=partial, note=PARTIAL_NOTE)
    return {
        "ok": checked > 0 and not mismatches and not independent,
        "checked": checked,
        "mismatches": mismatches,
        "independent": block,
    }


def answer_check(cfg: Config, root: Path = Path("benchmark")) -> dict:
    family = families.load_family(cfg)
    primary = cfg.benchmark_dir().name
    extras = EXTRA_VERSIONS if cfg.family == "pipenet" else ()
    names = [primary, *(v for v in extras if (root / v).is_dir())]
    versions = {name: _check(family, root / name) for name in names}
    result = {
        **versions[primary],
        "ok": all(block["ok"] for block in versions.values()),
        "versions": versions,
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result
