import json
from pathlib import Path

import numpy as np

TIERS = ("easy", "frontier", "beyond")

PROTOCOL = (
    "Trace the plan by hand from the image alone. Do not open task.json or the scene. "
    "First list which fixtures receive water. Then compare your traced answer with the "
    "stored answer in the table. Finish with a final line in the form `ANSWER: F1, F3` "
    "or `ANSWER: NONE`."
)

HEADER = "| task_id | tier | image | stored answer | traced answer | match | notes |"
DIVIDER = "| --- | --- | --- | --- | --- | --- | --- |"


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


def _answer_text(answer: list[str]) -> str:
    if not answer:
        return "NONE"
    return ", ".join(sorted(answer, key=lambda fixture: int(fixture[1:])))


def handcheck_sheet(benchmark: Path, n: int, seed: int) -> str:
    lines = ["# Hand check sheet", "", PROTOCOL, "", HEADER, DIVIDER]
    for path in _pick(_tier_lists(benchmark), n, seed):
        task = json.loads(path.read_text())
        image = (path.parent / "image.png").relative_to(benchmark).as_posix()
        answer = _answer_text(task["answer"])
        lines.append(f"| {task['task_id']} | {task['tier']} | {image} | {answer} |  |  |  |")
    return "\n".join(lines) + "\n"
