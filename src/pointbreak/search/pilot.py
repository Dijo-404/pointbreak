import json
from pathlib import Path

from .. import build, families
from ..config import Config
from ..harness.types import Evaluator

EASY_INDEX = 2000
HARD_INDEX = 2005
MAX_TASKS_PER_CORNER = 5
MAX_N_PIPES = 80
EASY_X = (0.0, 0.0, 0.0)
HARD_X = (1.0, 1.0, 1.0)


def run_pilot(
    cfg: Config, alias: str, evaluate: Evaluator, report_path: Path = Path("reports/pilot.json")
) -> dict:
    k = cfg.pilot.tasks_per_corner
    if not 1 <= k <= MAX_TASKS_PER_CORNER:
        raise ValueError(f"pilot.tasks_per_corner must be 1 to {MAX_TASKS_PER_CORNER}, got {k}")
    family = families.load_family(cfg)
    easy = [build.build_task(family, EASY_X, EASY_INDEX + i, cfg.global_seed) for i in range(k)]
    hard = [build.build_task(family, HARD_X, HARD_INDEX + i, cfg.global_seed) for i in range(k)]
    correct = {r.task_id: r.correct for r in evaluate(easy + hard)}

    stats = {}
    for name, group in (("easy", easy), ("hard", hard)):
        right = sum(correct[t.task_id] for t in group)
        stats[name] = {"n": len(group), "accuracy": right / len(group)}
    easy_acc, hard_acc = stats["easy"]["accuracy"], stats["hard"]["accuracy"]
    flat = easy_acc < cfg.pilot.easy_min or hard_acc > cfg.pilot.hard_max

    widen = []
    n_pipes = cfg.params["n_pipes"]
    if easy_acc < cfg.pilot.easy_min:
        widen.append(
            f"Easy corner accuracy {easy_acc:.2f} is below easy_min {cfg.pilot.easy_min}. "
            f"Lower the n_pipes lower bound (now {n_pipes.low:g}) so the easy end is easier."
        )
    if hard_acc > cfg.pilot.hard_max:
        widen.append(
            f"Hard corner accuracy {hard_acc:.2f} is above hard_max {cfg.pilot.hard_max}. "
            f"Raise the n_pipes upper bound (now {n_pipes.high:g}) up to {MAX_N_PIPES} "
            "so the hard end is harder."
        )

    for name in ("easy", "hard"):
        s = stats[name]
        print(f"{alias} {name} n={s['n']} accuracy={s['accuracy']:.2f}")

    report = json.loads(report_path.read_text()) if report_path.exists() else {}
    report[alias] = {**stats, "flat": flat}
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    return {"alias": alias, **stats, "flat": flat, "widen": widen}
