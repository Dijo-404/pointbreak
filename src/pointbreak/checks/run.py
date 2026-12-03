from pathlib import Path

from .. import families, rejections
from ..build import build_task
from ..config import Config
from ..harness.types import Mode
from . import answer, blind, calibration, rebuild


def run_all(cfg: Config, run: str, mode: Mode) -> dict:
    skipped = []
    rebuild_result = rebuild.rebuild_check(cfg, cfg.validators.rebuild_tasks)

    benchmark = Path("benchmark") / cfg.emit.version
    answer_result = None
    if benchmark.exists():
        answer_result = answer.answer_check(cfg, benchmark)
    else:
        skipped.append("answer")

    blind_result = {alias: blind.blind_baseline(cfg, alias, mode) for alias in cfg.vision_models()}

    calibration_result = None
    if (Path("runs") / run).exists():
        calibration_result = calibration.calibration(cfg, run)
    else:
        skipped.append("calibration")

    family = families.load_family(cfg)
    validate_result = {}
    for index, x in rebuild.rebuild_points(cfg, cfg.validators.rebuild_tasks):
        task = build_task(family, x, index, cfg.global_seed)
        messages = family.validate(task)
        if messages:
            for message in messages:
                rejections.log_rejection("validate", task.task_id, message)
            validate_result[task.task_id] = messages

    return {
        "ok": rebuild_result["ok"],
        "rebuild": rebuild_result,
        "answer": answer_result,
        "blind": blind_result,
        "calibration": calibration_result,
        "validate": validate_result,
        "skipped": skipped,
    }
