import re
import shutil
import warnings

import numpy as np
import pytesseract
from pydantic import ValidationError

from ...config import load_config
from ...rejections import log_rejection
from ..base import Task
from . import answer, render
from .schema import Scene

REACH_MIN = 0.2
REACH_MAX = 0.8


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

    fixtures = len(task.scene["fixtures"])
    share = len(recomputed) / fixtures if fixtures else 0.0
    low, high = _reach_bounds()
    if not low <= share <= high:
        detail = f"reach {share:.2f} outside [{low}, {high}]"
        problems.append(_problem(task, "trivial_answer", detail))

    if shutil.which("tesseract") is None:
        warnings.warn("tesseract not found, skipping label legibility check", stacklevel=2)
    else:
        for label in _illegible_labels(task.scene, task.seed):
            problems.append(_problem(task, "illegible", f"label {label} is not legible"))
    return problems


def _problem(task: Task, kind: str, detail: str) -> str:
    log_rejection(kind, task.task_id, detail)
    return f"{kind}: {detail}"


def _reach_bounds() -> tuple[float, float]:
    try:
        cfg = load_config().validators
    except OSError:
        return REACH_MIN, REACH_MAX
    return cfg.reach_min, cfg.reach_max


def _illegible_labels(scene: dict, seed: int) -> list[str]:
    rng = np.random.default_rng(seed)
    image = render.draw_clean(scene, rng)
    expected = [*scene["fixtures"], *(valve["label"] for valve in scene["valves"])]
    if not expected:
        return []
    # tesseract reads the digit 1 as the letter l unless limited to the label characters
    chars = "".join(sorted(set("".join(expected))))
    config = f"--psm 11 -c tessedit_char_whitelist={chars}"
    tokens = set(re.findall(r"\w+", pytesseract.image_to_string(image, config=config)))
    return [label for label in expected if label not in tokens]
