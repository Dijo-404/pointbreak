import difflib
import shutil
import warnings

import numpy as np
import pytesseract
from PIL import Image, ImageOps
from pydantic import ValidationError

from ...config import load_config
from ...rejections import log_rejection
from ..base import Task
from . import answer, render
from .schema import Scene

REACH_MIN = 0.2
REACH_MAX = 0.8
OCR_SCALE = 3
OCR_BORDER = 10
OCR_MATCH_MIN = 0.5
LABEL_CHARS = "FV0123456789"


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


def _read_label(crop: Image.Image) -> str:
    crop = ImageOps.autocontrast(crop.convert("L"))
    crop = crop.resize((crop.width * OCR_SCALE, crop.height * OCR_SCALE), Image.LANCZOS)
    crop = crop.point(lambda v: 255 if v > 128 else 0)
    # A white margin, not the surrounding pixels: another label can sit right at the box edge.
    crop = ImageOps.expand(crop, border=OCR_BORDER * OCR_SCALE, fill=255)
    config = f"--psm 7 -c tessedit_char_whitelist={LABEL_CHARS}"
    return pytesseract.image_to_string(crop, config=config).strip()


def _matches(label: str, read: str) -> bool:
    # shortcut: tesseract drops serif digits, so half a match passes; tighten if faint ones slip.
    return difflib.SequenceMatcher(None, read, label).ratio() >= OCR_MATCH_MIN


def _illegible_labels(scene: dict, seed: int) -> list[str]:
    rng = np.random.default_rng(seed)
    image = render.draw_clean(scene, rng).convert("L")
    expected = {*scene["fixtures"], *(valve["label"] for valve in scene["valves"])}
    boxes = [(text, box) for text, _, box in render._plan(scene).labels if text in expected]
    return [text for text, box in boxes if not _matches(text, _read_label(image.crop(box)))]
