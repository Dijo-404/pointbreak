import json
import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import numpy as np
import typer
from pydantic import ValidationError
from scipy.stats import qmc

from .. import io
from ..build import build_task
from ..config import Config, load_config
from ..families.base import Task
from ..families.pipenet import PipeNet, leak, pressure
from ..families.pipenet.answer import reachable
from ..families.pipenet.schema import Scene
from ..rejections import muted
from ..search.fit import predict
from . import write
from .tiers import classify
from .types import Entry

OUT = Path("benchmark") / "v1-extra"
FIRST_INDEX = {"leak": 8000, "pressure": 9000}
PER_TIER = {"easy": 7, "frontier": 7, "beyond": 6}
MAX_CANDIDATES = 1000
BATCH_BITS = 6
MIN_PRESSURE = 10.0
MIN_GAP = 0.1
EXTRA_KEYS = ("tier", "x", "index", "p_hat", "question_type", "tier_basis")


class ExtraFamily(PipeNet):
    def __init__(self, params: dict, kind: str):
        super().__init__(params, (kind,))
        self.kind = kind

    def make_question(self, scene_: dict, rng: np.random.Generator) -> str:
        if self.kind == "leak":
            return leak.make_feed_question(scene_, rng)
        return pressure.make_wet_question(scene_, rng)


def tier_basis(reference: str) -> str:
    return f"proxy: {reference} reachability fit"


def check(cfg: Config, kind: str, task: Task) -> list[str]:
    try:
        Scene.model_validate(task.scene)
    except ValidationError as err:
        return [f"schema: {err}"]
    problems = []
    if PipeNet(cfg.params).answer(task.scene, task.question) != sorted(task.answer):
        problems.append("answer")
    share = len(reachable(task.scene)) / len(task.scene["fixtures"])
    if not cfg.validators.reach_min <= share <= cfg.validators.reach_max:
        problems.append("trivial_answer")
    if not task.answer:
        problems.append("empty_answer")
    if kind == "pressure":
        wet = sorted(pressure.wet_pressures(task.scene).values())
        if len(wet) < 2:
            problems.append("single_wet_fixture")
        elif wet[0] < MIN_PRESSURE:
            problems.append("low_pressure")
        elif wet[1] - wet[0] < MIN_GAP:
            problems.append("pressure_tie")
    return problems


def _candidates(cfg: Config, kind: str) -> Iterator[tuple[int, tuple[float, ...]]]:
    sobol = qmc.Sobol(d=len(cfg.params), scramble=True, seed=cfg.global_seed + FIRST_INDEX[kind])
    size = 1 << BATCH_BITS
    for k in range(MAX_CANDIDATES):
        if k % size == 0:
            batch = sobol.random_base2(BATCH_BITS)
        yield k, tuple(float(v) for v in batch[k % size])


def select(
    cfg: Config, kind: str, coefs: dict[str, np.ndarray], reference: str, counts: dict[str, int]
) -> tuple[list[Entry], Counter]:
    family = ExtraFamily(cfg.params, kind)
    got = {tier: 0 for tier in counts}
    entries: list[Entry] = []
    rejected: Counter = Counter()
    for k, x in _candidates(cfg, kind):
        if all(got[tier] >= counts[tier] for tier in counts):
            break
        p_hat = {a: float(predict(c, np.atleast_2d(x))[0]) for a, c in coefs.items()}
        tier = classify(p_hat[reference], cfg)
        if tier not in got or got[tier] >= counts[tier]:
            continue
        index = FIRST_INDEX[kind] + k
        try:
            task = build_task(family, x, index, cfg.global_seed)
        except (ValueError, RuntimeError) as err:
            rejected[re.sub(r"\d+", "N", str(err))] += 1
            continue
        problems = check(cfg, kind, task)
        rejected.update(problem.split(":")[0] for problem in problems)
        if not problems:
            got[tier] += 1
            entries.append(Entry(task=task, tier=tier, x=x, index=index, p_hat=p_hat))
    short = [tier for tier in counts if got[tier] < counts[tier]]
    if short:
        raise RuntimeError(f"extra {kind}: tiers short after {MAX_CANDIDATES} candidates: {short}")
    return entries, rejected


def rebuild(cfg: Config, record: dict, seed: int) -> Task:
    family = ExtraFamily(cfg.params, record["question_type"])
    with muted():
        return build_task(family, tuple(record["x"]), record["index"], seed)


def verify(cfg: Config, out: Path, seed: int, n: int | None = None) -> dict:
    family = PipeNet(cfg.params)
    paths = sorted(out.glob("*/*/task.json"))
    wrong, drifted = [], []
    for path in paths:
        record = json.loads(path.read_text())
        if family.answer(record["scene"], record["question"]) != record["answer"]:
            wrong.append(record["task_id"])
    for path in paths[:n]:
        record = json.loads(path.read_text())
        task = rebuild(cfg, record, seed)
        text = json.dumps(
            io.task_record(task, **{k: record[k] for k in EXTRA_KEYS}), indent=2, sort_keys=True
        )
        same_image = io.png_bytes(task.image) == (path.parent / "image.png").read_bytes()
        if not same_image or text + "\n" != path.read_text():
            drifted.append(record["task_id"])
    rebuilt = len(paths[:n])
    ok = not wrong and not drifted
    return {
        "ok": ok,
        "answers_checked": len(paths),
        "answer_mismatches": wrong,
        "rebuilt": rebuilt,
        "rebuild_mismatches": drifted,
    }


def run_extra(
    cfg: Config,
    run: str = "main",
    reference: str = "luna",
    out: Path = OUT,
    counts: dict[str, int] | None = None,
) -> Path:
    counts = counts or PER_TIER
    manifest = out / write.MANIFEST
    if manifest.exists() and "tier_basis" not in json.loads(manifest.read_text()):
        raise ValueError(f"{out} holds another benchmark")
    fits = {
        alias: json.loads(Path(f"runs/{run}/{alias}/fits.json").read_text())
        for alias in cfg.vision_models()
    }
    coefs = {alias: np.asarray(fit["coef"], dtype=float) for alias, fit in fits.items()}
    rejected = {}
    with muted():
        for kind in FIRST_INDEX:
            entries, rejected[kind] = select(cfg, kind, coefs, reference, counts)
            for entry in entries:
                io.save_task(
                    entry.task,
                    out / entry.tier / entry.task.task_id,
                    tier=entry.tier,
                    x=list(entry.x),
                    index=entry.index,
                    p_hat=entry.p_hat,
                    question_type=kind,
                    tier_basis=tier_basis(reference),
                )
    body = write._manifest(cfg, fits, out)
    body.update(
        tier_basis=tier_basis(reference),
        tier_note=(
            "tiers are the reachability fit's p_hat at the same dial settings, thresholds as "
            "in v1; no model was run on leak or pressure questions, so they are not calibrated"
        ),
        question_types={
            "leak": {"first_index": FIRST_INDEX["leak"], "template": leak.FEED_QUESTION},
            "pressure": {"first_index": FIRST_INDEX["pressure"], "template": pressure.QUESTION_WET},
        },
        counts=counts,
        rejected={kind: dict(sorted(found.items())) for kind, found in rejected.items()},
        checks=verify(cfg, out, cfg.global_seed),
    )
    manifest.write_text(json.dumps(body, indent=2, sort_keys=True) + "\n")
    return out


def main(
    run: str = "main",
    reference: str = "luna",
    seed: int | None = None,
    out: Path = OUT,
    config: Path = Path("config.yaml"),
) -> None:
    cfg = load_config(config)
    if seed is not None:
        cfg = cfg.model_copy(update={"global_seed": seed})
    typer.echo(run_extra(cfg, run, reference, out))


if __name__ == "__main__":
    typer.run(main)
