import asyncio
import json
import math
import os
from collections import Counter
from pathlib import Path

import pandas as pd

from pointbreak import build
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.harness.backends import make_backend
from pointbreak.harness.cache import SqliteCache
from pointbreak.harness.client import Client
from pointbreak.harness.image import prepare
from pointbreak.harness.parse import parse, score
from pointbreak.harness.types import Mode
from pointbreak.search import X_COLS, fit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports" / "truncation_rerun.json"
MODE = Mode(os.environ.get("POINTBREAK_MODE", Mode.replay))


def rerun(alias: str, base, cfg, family) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    calls = pd.read_parquet(ROOT / "runs" / "main" / alias / "calls.parquet")
    failed = calls[calls["parse_fail"]]
    tasks = [
        build.build_task(family, tuple(r[c] for c in X_COLS), int(r["index"]), cfg.global_seed)
        for _, r in failed.iterrows()
    ]
    assert [t.task_id for t in tasks] == failed["task_id"].tolist()
    pngs = [prepare(t.image, cfg.settings.image_long_side) for t in tasks]
    cache = SqliteCache(ROOT / "cache" / "responses.db")
    provider = make_backend(cfg.models[alias].provider)
    new, old = Client(cfg, provider, cache, MODE), Client(base, provider, cache, Mode.replay)

    async def ask_all():
        args = [
            (alias, t.task_id, png, t.question, family.system_prompt)
            for t, png in zip(tasks, pngs, strict=True)
        ]
        return await asyncio.gather(*(new.ask(*a) for a in args)), await asyncio.gather(
            *(old.ask(*a) for a in args)
        )

    new_r, old_r = asyncio.run(ask_all())
    rows = []
    for (idx, row), task, n, o in zip(failed.iterrows(), tasks, new_r, old_r):
        parsed = parse(n.text)
        correct, jaccard = score(parsed, task.answer)
        rows.append(
            {
                "calls_row": int(idx),
                "task_id": task.task_id,
                "n_pipes": int(row["n_pipes"]),
                "old_completion_tokens": o.usage.get("completion_tokens"),
                "completion_tokens": n.usage.get("completion_tokens"),
                "finish_reason": n.usage.get("finish_reason"),
                "cost": n.usage.get("cost", 0.0),
                "parsed": parsed,
                "correct": correct,
                "jaccard": jaccard,
            }
        )
    summary = {
        "n": len(rows),
        "old_completion_tokens_eq_max": sum(r["old_completion_tokens"] == 6000 for r in rows),
        "parsed": sum(r["parsed"] is not None for r in rows),
        "correct": sum(r["correct"] for r in rows),
        "finish_reason": dict(Counter(r["finish_reason"] for r in rows)),
        "completion_tokens": sum(r["completion_tokens"] or 0 for r in rows),
        "max_completion_tokens": max(r["completion_tokens"] or 0 for r in rows),
        "cost_usd": math.fsum(r["cost"] for r in rows),
        "tasks": rows,
    }
    replaced = calls.copy()
    for r in rows:
        replaced.loc[r["calls_row"], ["correct", "parse_fail"]] = [
            r["correct"],
            r["parsed"] is None,
        ]
    return summary, calls, replaced


def pb(result: dict) -> dict:
    keys = ("n", "coef", "se", "ci95", "pointbreaks")
    return {k: result[k] for k in keys}


if __name__ == "__main__":
    base = load_config(ROOT / "config.yaml")
    cfg = load_config(ROOT / "config.truncation.yaml")
    family = load_family(cfg)
    out = {"max_tokens": {"main": base.settings.max_tokens, "rerun": cfg.settings.max_tokens}}
    for alias in base.vision_models():
        summary, calls, replaced = rerun(alias, base, cfg, family)
        main_fit = json.loads((ROOT / "runs" / "main" / alias / "fits.json").read_text())
        out[alias] = {
            **summary,
            "refit_matches_main_fits_json": fit.fit_run(calls, base) == main_fit,
            "main_pointbreaks": main_fit["pointbreaks"],
            "refit_with_reruns": pb(fit.fit_run(replaced, base)),
        }
        print(alias, {k: v for k, v in summary.items() if k != "tasks"})
    out["total_cost_usd"] = math.fsum(out[a]["cost_usd"] for a in base.vision_models())
    OUT.write_text(json.dumps(out, indent=2, sort_keys=True) + "\n")
