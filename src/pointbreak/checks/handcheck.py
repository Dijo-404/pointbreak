import json
import re
from pathlib import Path

import numpy as np

TIERS = ("easy", "frontier", "beyond")

PROTOCOL = (
    "Trace the plan by hand from the image alone. Do not open task.json, the key or the scene. "
    "First list which fixtures receive water. Then fill the traced answer. "
    "Finish with a final line in the form `ANSWER: F1, F3` or `ANSWER: NONE`."
)

HEADER = "| task_id | tier | image | traced answer | match | notes |"
DIVIDER = "| --- | --- | --- | --- | --- | --- |"


def _tier_lists(benchmark: Path) -> dict[str, list[Path]]:
    return {tier: sorted(benchmark.glob(f"{tier}/*/task.json")) for tier in TIERS}


def _pick(tiers: dict[str, list[Path]], n: int, seed: int) -> list[Path]:
    rng = np.random.default_rng(seed)
    lists = [list(tiers[tier]) for tier in TIERS]
    for paths in lists:
        rng.shuffle(paths)
    chosen: list[Path] = []
    depth = max((len(paths) for paths in lists), default=0)
    for i in range(depth):
        for paths in lists:
            if len(chosen) < n and i < len(paths):
                chosen.append(paths[i])
    return chosen


def _sorted_fixtures(fixtures: list[str]) -> list[str]:
    return sorted(fixtures, key=lambda fixture: int(fixture[1:]))


def _rows(benchmark: Path, n: int, seed: int) -> list[tuple[dict, str]]:
    rows = []
    for path in _pick(_tier_lists(benchmark), n, seed):
        task = json.loads(path.read_text())
        image = (path.parent / "image.png").relative_to(benchmark).as_posix()
        rows.append((task, image))
    return rows


def handcheck_sheet(benchmark: Path, n: int, seed: int) -> str:
    lines = ["# Hand check sheet", "", PROTOCOL, "", HEADER, DIVIDER]
    for task, image in _rows(benchmark, n, seed):
        lines.append(f"| {task['task_id']} | {task['tier']} | {image} |  |  |  |")
    return "\n".join(lines) + "\n"


def handcheck_key(benchmark: Path, n: int, seed: int) -> dict[str, list[str]]:
    return {
        task["task_id"]: _sorted_fixtures(task["answer"]) for task, _ in _rows(benchmark, n, seed)
    }


def _parse(cell: str) -> list[str] | None:
    text = cell.strip().removeprefix("ANSWER:").strip()
    if not text:
        return None
    if text.upper() == "NONE":
        return []
    return _sorted_fixtures([part for part in re.split(r"[\s,]+", text) if part])


def score(sheet: str, key: dict[str, list[str]]) -> dict:
    scored, matches, unscored, seen = 0, 0, [], set()
    for line in sheet.splitlines():
        if not line.startswith("| ") or "task_id" in line or set(line) <= set("|- "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        task_id, answer = cells[0], _parse(cells[3])
        if task_id not in key:
            raise ValueError(f"{task_id} is not in the key")
        seen.add(task_id)
        if answer is None:
            unscored.append(task_id)
            continue
        scored += 1
        matches += answer == key[task_id]
    unscored += [task_id for task_id in key if task_id not in seen]
    return {
        "scored": scored,
        "matches": matches,
        "match_rate": matches / scored if scored else None,
        "unscored": unscored,
    }
