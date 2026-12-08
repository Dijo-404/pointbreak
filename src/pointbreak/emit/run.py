import json
from pathlib import Path

import numpy as np

from ..build import build_task
from ..config import Config
from ..families import load_family
from ..search.loop import read_calls
from . import tiers, write


def run_emit(cfg: Config, run: str, reference: str, out: Path, strategy: str = "first") -> Path:
    if reference != cfg.emit.reference:
        raise ValueError(f"reference {reference!r} differs from config {cfg.emit.reference!r}")
    for alias in cfg.vision_models():
        calls = Path(f"runs/{run}/{alias}/calls.parquet")
        if calls.exists():  # the family check needs the calls the fits came from
            read_calls(calls, cfg.family)
    fits = {
        alias: json.loads(Path(f"runs/{run}/{alias}/fits.json").read_text())
        for alias in cfg.vision_models()
    }
    coefs = {alias: np.asarray(fit["coef"], dtype=float) for alias, fit in fits.items()}
    family = load_family(cfg)
    entries = tiers.select(cfg, family, coefs, strategy)
    for entry in entries:
        if entry.tier == "frontier":
            entry.twin = build_task(family, entry.x, entry.index, cfg.global_seed, flip=entry.flip)
    return write.write_benchmark(cfg, entries, fits, out)
