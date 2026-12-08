import numpy as np
from scipy.stats import qmc

from ..build import build_task
from ..config import Config
from ..families.base import TaskFamily
from ..rejections import log_rejection
from ..search.fit import predict
from . import twins
from .types import Entry

FIRST_INDEX = 3000
MAX_CANDIDATES = 1000


def classify(p_hat: float, cfg: Config) -> str | None:
    emit = cfg.emit
    if p_hat >= emit.easy_min:
        return "easy"
    if emit.frontier_low <= p_hat <= emit.frontier_high:
        return "frontier"
    if p_hat <= emit.beyond_max:
        return "beyond"
    return None


def select(
    cfg: Config, family: TaskFamily, coefs: dict[str, np.ndarray], strategy: str = "first"
) -> list[Entry]:
    tiers = ("easy", "frontier", "beyond")
    counts = {tier: 0 for tier in tiers}
    entries: list[Entry] = []
    sobol = qmc.Sobol(d=len(cfg.params), scramble=True, seed=cfg.global_seed)
    k = 0
    while k < MAX_CANDIDATES and any(counts[t] < cfg.emit.per_tier for t in tiers):
        for x in sobol.random(cfg.search.candidates):
            if k == MAX_CANDIDATES or all(counts[t] >= cfg.emit.per_tier for t in tiers):
                break
            point = tuple(float(v) for v in x)
            entry = _candidate(cfg, family, coefs, point, k, counts, strategy)
            k += 1
            if entry is not None:
                counts[entry.tier] += 1
                entries.append(entry)
    short = [t for t in tiers if counts[t] < cfg.emit.per_tier]
    if short:
        raise RuntimeError(f"emit: tiers short after {MAX_CANDIDATES} candidates: {short}")
    return entries


def _candidate(
    cfg: Config,
    family: TaskFamily,
    coefs: dict[str, np.ndarray],
    x: tuple[float, ...],
    k: int,
    counts: dict[str, int],
    strategy: str,
) -> Entry | None:
    index = FIRST_INDEX + k
    p_hat = {
        alias: float(predict(coefs[alias], np.atleast_2d(x))[0])
        for alias in cfg.vision_models()
    }
    tier = classify(p_hat[cfg.emit.reference], cfg)
    if tier is None or counts[tier] >= cfg.emit.per_tier:
        return None
    task = build_task(family, x, index, cfg.global_seed)
    errors = family.validate(task)
    if errors:
        log_rejection("validate", task.task_id, "; ".join(errors))
        return None
    flip = None
    if tier == "frontier":
        band = (cfg.validators.reach_min, cfg.validators.reach_max)
        flip = twins.find_flip(family, x, index, cfg.global_seed, strategy, band)
        if flip is None:
            detail = "no valve changes the reachable set"
            if strategy == "matched":
                detail = "no single flip changes the answer with both reaches in band"
            log_rejection("twin_invalid", task.task_id, detail)
            return None
    return Entry(task=task, tier=tier, x=x, index=index, p_hat=p_hat, flip=flip)
