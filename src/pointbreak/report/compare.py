import json
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import load_config
from ..search import X_COLS
from ..search.fit import predict
from ..stats import brier, wilson
from .forms import discover

REPORT = Path("reports") / "comparison.json"
ENVELOPE = Path("reports") / "reliability_envelope.json"
CONFIGS = {"main": "config.yaml", "extra": "config.extra.yaml"}
SHARED = Path("runs") / "shared_holdout"
CACHE = Path("cache") / "responses.db"
TARGETS = ("0.9", "0.75", "0.5")
NOTE = {
    "primary": "n_pipes pointbreak at crossing 0.3, degradation 0, 95% percentile bootstrap",
    "envelope": "p=0.9 is a policy example, not a guarantee; p=0.5 is the research frontier",
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text())


def _pinned(alias: str) -> tuple[str | None, str | None, str | None]:
    for path in CONFIGS.values():
        model = load_config(path).models.get(alias)
        if model is not None:
            return model.id, model.provider, path
    return None, None, None


def _primary(fits: dict, stop: float) -> dict | None:
    for pb in fits["pointbreaks"]:
        at = pb["at"]
        if pb["dial"] != "n_pipes" or at["crossing_rate"] != stop or at["degradation"] != 0.0:
            continue
        ci = pb["natural_ci95"]
        return {
            "natural": pb["natural"],
            "natural_ci95": ci,
            "ci_width": None if ci is None else ci[1] - ci[0],
            "status": pb["status"],
        }
    return None


def _envelope(run: str | None, alias: str) -> dict | None:
    if run is None or not ENVELOPE.exists():
        return None
    entry = _json(ENVELOPE).get("runs", {}).get(run, {}).get(alias)
    if entry is None:
        return None
    setting = entry["settings"][0]
    return {
        "degradation": setting["at"]["degradation"],
        "targets": {
            t: {k: setting["targets"][t][k] for k in ("natural", "natural_ci95", "flags")}
            for t in TARGETS
        },
        "automate_max_pipes": setting["automate_max_pipes"],
        "automate_certified": setting["automate_certified"],
    }


def _shared(alias: str, fits: dict | None) -> dict | None:
    path = SHARED / alias / "calls.parquet"
    if not path.is_file():
        return None
    frame = pd.read_parquet(path)
    y = frame["correct"].astype(int)
    k, n = int(y.sum()), len(y)
    out = {"n": n, "correct": k, "accuracy": k / n, "wilson95": list(wilson(k, n))}
    if fits is not None:
        p = predict(np.array(fits["coef"]), frame[list(X_COLS)].to_numpy(dtype=float))
        out["brier"] = brier(p.tolist(), y.tolist())
    return out


def _cache(model_id: str | None) -> dict:
    if model_id is None or not CACHE.is_file():
        return {"calls": None, "usd": None}
    with closing(sqlite3.connect(f"file:{CACHE}?mode=ro", uri=True)) as conn:
        rows = conn.execute("SELECT usage_json FROM responses WHERE model = ?", (model_id,))
        usage = [json.loads(raw or "{}") for (raw,) in rows]
    return {"calls": len(usage), "usd": sum(u.get("cost", 0.0) for u in usage)}


def row(alias: str, run: str | None) -> dict:
    model_id, provider, config = _pinned(alias)
    family = model_id.split("/")[0] if model_id and "/" in model_id else provider
    run_dir = Path("runs", run, alias) if run else None
    fits_path = run_dir / "fits.json" if run_dir else None
    fits = _json(fits_path) if fits_path and fits_path.is_file() else None
    stop = load_config(CONFIGS[run]).search.stop_crossing if fits else None
    frames = {
        "run": pd.read_parquet(run_dir / "calls.parquet") if run_dir else None,
        "shared": pd.read_parquet(SHARED / alias / "calls.parquet")
        if (SHARED / alias / "calls.parquet").is_file()
        else None,
    }
    present = [f for f in frames.values() if f is not None]
    fails = pd.concat([f["parse_fail"] for f in present]) if present else pd.Series(dtype=bool)
    return {
        "alias": alias,
        "run": run,
        "pinned_id": model_id,
        "provider": provider,
        "family": family,
        "config": config,
        "partial": bool(fits and fits.get("partial")),
        "primary_pointbreak": _primary(fits, stop) if fits else None,
        "shared_holdout": _shared(alias, fits),
        "envelope": _envelope(run, alias),
        "cache": _cache(model_id),
        "calls_on_disk": {k: None if f is None else len(f) for k, f in frames.items()},
        "parse_fail_rate": float(fails.astype(bool).mean()) if len(fails) else None,
    }


def run() -> dict:
    found = discover()
    shared = [p.parent.name for p in SHARED.glob("*/calls.parquet")]
    rows = [row(alias, found.get(alias)) for alias in sorted(set(found) | set(shared))]
    report = {"notes": NOTE, "rows": rows}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main() -> None:
    for item in run()["rows"]:
        print(item["alias"], item["pinned_id"], item["cache"]["calls"])


if __name__ == "__main__":
    main()
