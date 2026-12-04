import json
from pathlib import Path

import pandas as pd

from ..build import build_task
from ..config import Config
from ..families.pipenet import PipeNet
from .classify import CLASSES, classify, consistent_with

REPORT = Path("reports/attribution.json")


def _counted(found: dict[str, list[str]]) -> dict:
    return {name: {"count": len(ids), "task_ids": sorted(ids)} for name, ids in found.items()}


def _classes(cfg: Config, family: PipeNet, calls: pd.DataFrame) -> dict:
    found: dict[str, list[str]] = {name: [] for name in CLASSES}
    consistent: dict[str, list[str]] = {name: [] for name in CLASSES[:-1]}
    wrong = calls[~calls["correct"].astype(bool) & ~calls["parse_fail"].astype(bool)]
    for row in wrong.to_dict("records"):
        x = (row["x_pipes"], row["x_cross"], row["x_degr"])
        task = build_task(family, x, row["index"], cfg.global_seed)
        if task.task_id != row["task_id"]:
            raise ValueError(f"task {row['task_id']} rebuilt as {task.task_id}")
        predicted = json.loads(row["parsed"])
        found[classify(task.scene, predicted)].append(task.task_id)
        for name in consistent_with(task.scene, predicted):
            consistent[name].append(task.task_id)
    return {**_counted(found), "consistent": _counted(consistent)}


def run_attribution(cfg: Config, run: str) -> dict:
    paths = sorted((Path("runs") / run).glob("*/calls.parquet"))
    if not paths:
        raise FileNotFoundError(f"no calls.parquet under runs/{run}")
    family = PipeNet(cfg.params)
    report = {p.parent.name: _classes(cfg, family, pd.read_parquet(p)) for p in paths}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report
