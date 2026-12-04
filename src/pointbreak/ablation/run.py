import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ..config import Config
from ..emit.load import frontier_set
from ..families.pipenet import PipeNet
from ..harness.evaluate import make_evaluator
from ..harness.types import Mode, Result
from ..stats import wilson
from . import code, text

BENCHMARK = Path("benchmark/v1")
REPORT = Path("reports/ablation.json")


def _entry(results: list[Result]) -> dict:
    k, n = sum(r.correct for r in results), len(results)
    return {"n": n, "accuracy": k / n, "wilson": list(wilson(k, n))}


def run_ablation(cfg: Config, run: str, mode: Mode) -> dict:
    tasks = frontier_set(BENCHMARK, PipeNet(cfg.params), cfg.ablation.tasks)
    if len(tasks) < cfg.ablation.tasks:
        raise ValueError(f"ablation needs {cfg.ablation.tasks} tasks, got {len(tasks)}")
    with ThreadPoolExecutor() as pool:
        jobs = {}
        for alias in cfg.vision_models():
            jobs["vision", alias] = pool.submit(
                lambda a: make_evaluator(cfg, a, mode)(tasks), alias
            )
            jobs["text", alias] = pool.submit(text.run_arm, cfg, tasks, alias, mode)
        jobs["code", cfg.ablation.code_model] = pool.submit(code.run_arm, cfg, tasks, mode)
        report: dict = {}
        for (arm, alias), job in jobs.items():
            report.setdefault(arm, {})[alias] = _entry(job.result())
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report
