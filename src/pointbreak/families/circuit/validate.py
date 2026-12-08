from pydantic import ValidationError

from ...config import load_config
from ...rejections import log_rejection
from ..base import Task
from . import answer, guard
from .schema import Scene


def validate(task: Task) -> list[str]:
    try:
        Scene.model_validate(task.scene)
    except ValidationError as err:
        return [_problem(task, "schema", str(err))]

    problems = []
    recomputed = answer.answer(task.scene, task.question)
    if recomputed != sorted(task.answer):
        detail = f"recomputed {recomputed}, stored {sorted(task.answer)}"
        problems.append(_problem(task, "answer", detail))
    verdict = guard.check(task.scene, *_share_bounds())
    if verdict:
        problems.append(_problem(task, *verdict))
    return problems


def _problem(task: Task, kind: str, detail: str) -> str:
    log_rejection(kind, task.task_id, detail)
    return f"{kind}: {detail}"


def _share_bounds() -> tuple[float, float]:
    try:
        cfg = load_config().validators
    except OSError:
        return guard.SHARE_LOW, guard.SHARE_HIGH
    return cfg.reach_min, cfg.reach_max
