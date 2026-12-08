from pydantic import ValidationError

from ...rejections import log_rejection
from ..base import Task
from . import answer, guard
from .schema import Scene


def validate(task: Task, long_side: int, reach: tuple[float, float]) -> list[str]:
    try:
        Scene.model_validate(task.scene)
    except ValidationError as err:
        return [_problem(task, "schema", str(err))]

    problems = []
    recomputed = answer.answer(task.scene, task.question)
    if recomputed != sorted(task.answer):
        detail = f"recomputed {recomputed}, stored {sorted(task.answer)}"
        problems.append(_problem(task, "answer", detail))
    verdict = guard.check(task.scene, long_side, *reach)
    if verdict:
        problems.append(_problem(task, *verdict))
    return problems


def _problem(task: Task, kind: str, detail: str) -> str:
    log_rejection(kind, task.task_id, detail)
    return f"{kind}: {detail}"
