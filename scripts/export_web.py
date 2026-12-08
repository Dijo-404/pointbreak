import json
import shutil
import sqlite3
import subprocess
from collections import Counter
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from pointbreak import stats
from pointbreak.harness.parse import parse
from pointbreak.search import X_COLS
from pointbreak.search.fit import predict

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "benchmark" / "v1"
WEB = ROOT / "web"


def _read(path: Path):
    return json.loads(path.read_text())


def tasks() -> list[dict]:
    out = []
    images = WEB / "public" / "benchmark"
    images.mkdir(parents=True, exist_ok=True)
    folders = [
        (t, p.parent)
        for t in ("easy", "frontier", "beyond")
        for p in sorted((BENCH / t).glob("*/task.json"))
    ]
    folders += [("twin", p.parent) for p in sorted((BENCH / "frontier").glob("*/twin/task.json"))]
    for kind, folder in folders:
        rec = _read(folder / "task.json")
        scene = rec["scene"]
        shutil.copyfile(folder / "image.png", images / f"{rec['task_id']}.png")
        out.append(
            {
                "id": rec["task_id"],
                "tier": rec["tier"],
                "twinOf": rec.get("twin_of"),
                "flip": rec.get("flip"),
                "question": rec["question"],
                "answer": sorted(rec["answer"]),
                "params": rec["params"],
                "pHat": rec["p_hat"],
                "nFixtures": len(scene["fixtures"]),
                "nValves": len(scene["valves"]),
                "nOverpasses": len(scene["overpasses"]),
                "image": f"/benchmark/{rec['task_id']}.png",
            }
        )
    return out


def evidence_date() -> dict:
    paths = ["benchmark/v1", "reports", "runs/main"]
    cmd = ["git", "log", "-1", "--format=%cs %h", "--", *paths]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    return {"date": out[0], "commit": out[1]}


def extra() -> dict:
    ids = {
        a: m["id"]
        for a, m in yaml.safe_load((ROOT / "config.extra.yaml").read_text())["models"].items()
    }
    cache = sqlite3.connect(f"file:{ROOT / 'cache' / 'responses.db'}?mode=ro", uri=True)
    pilot = _read(ROOT / "runs" / "extra" / "pilot.json")
    out = {"models": {}, "fits": {}, "pilot": {}, "calibration": {}, "metrics": {}}
    with closing(cache):
        for folder in sorted((ROOT / "runs" / "extra").glob("*/fits.json")):
            a = folder.parent.name
            f, calls = _read(folder), pd.read_parquet(folder.parent / "calls.parquet")
            holdout = calls[calls["phase"] == "holdout"]
            p = predict(np.array(f["coef"]), holdout[X_COLS].to_numpy(dtype=float)).tolist()
            y = holdout["correct"].astype(int).tolist()
            usage = [
                json.loads(raw or "{}")
                for (raw,) in cache.execute(
                    "SELECT usage_json FROM responses WHERE model = ?", (ids[a],)
                )
            ]
            out["models"][a] = {"id": ids[a]}
            out["fits"][a] = {k: f[k] for k in ("n", "coef", "se", "ci95", "pointbreaks")}
            out["fits"][a]["partial"] = f.get("partial", False)
            out["pilot"][a] = pilot[a]
            if y:
                out["calibration"][a] = {
                    "n": len(y),
                    "brier": stats.brier(p, y),
                    "bins": stats.reliability_bins(p, y, bins=4),
                }
            out["metrics"][a] = {
                "calls": len(usage),
                "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
                "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
                "usd": sum(u.get("cost", 0.0) for u in usage),
                "parse_fail": int(calls["parse_fail"].sum()),
                "truncated": sum(u.get("finish_reason") == "length" for u in usage),
            }
    return out


def results() -> dict:
    fits = {a: _read(ROOT / "runs" / "main" / a / "fits.json") for a in ("haiku", "luna")}
    manifest = _read(BENCH / "manifest.json")
    lines = (ROOT / "reports" / "rejections.jsonl").read_text().splitlines()
    rej = Counter(json.loads(line)["kind"] for line in lines if line)
    attribution = _read(ROOT / "reports" / "attribution.json")
    rebuild = _read(ROOT / "reports" / "rebuild_check.json")
    mutation = _read(ROOT / "reports" / "mutation.json")
    return {
        "manifest": {
            k: manifest[k] for k in ("config_sha256", "git_commit", "global_seed", "python")
        },
        "evidence": evidence_date(),
        "models": {a: {"id": manifest["models"][a]["id"]} for a in fits},
        "fits": {
            a: {
                "n": f["n"],
                "coef": f["coef"],
                "se": f["se"],
                "ci95": f["ci95"],
                "pointbreaks": f["pointbreaks"],
            }
            for a, f in fits.items()
        },
        "pilot": _read(ROOT / "reports" / "pilot.json"),
        "calibration": _read(ROOT / "reports" / "calibration.json"),
        "ablation": _read(ROOT / "reports" / "ablation.json"),
        "phrasing": {
            a: {k: v[k] for k in ("formal", "casual", "gap", "ci95", "p_value")}
            for a, v in _read(ROOT / "reports" / "phrasing.json").items()
        },
        "attribution": {
            a: {
                "exclusive": {k: v["count"] for k, v in d.items() if k != "consistent"},
                "consistent": {k: v["count"] for k, v in d["consistent"].items()},
            }
            for a, d in attribution.items()
        },
        "attributionSummaries": _read(ROOT / "reports" / "attribution_summaries.json"),
        "validators": {
            "answerCheck": _read(ROOT / "reports" / "answer_check.json"),
            "rebuild": {k: rebuild[k] for k in ("n", "ok")},
            "blindBaseline": _read(ROOT / "reports" / "blind_baseline.json"),
            "mutation": {k: mutation[k] for k in ("killed", "total")},
            "rejections": dict(rej),
        },
        "metrics": _read(ROOT / "reports" / "metrics.json"),
        "extra": extra(),
        "tiers": {"easyMin": 0.8, "frontierLow": 0.35, "frontierHigh": 0.65, "beyondMax": 0.2},
        "range": {"nPipes": [8, 80], "crossingRate": [0, 0.6], "degradation": [0, 1]},
    }


def golden() -> list[dict]:
    cases = [
        "reasoning\nANSWER: F1, F3",
        "ANSWER: NONE",
        "answer: f2 ,f5",
        "no final line",
        "ANSWER: F1\nlater text\nANSWER: F2, F4",
        "ANSWER: F1, F1, F2",
        "The answer is F1.",
        "ANSWER: F10, F2",
        "ANSWER:F7",
        "ANSWER: F1, F2 trailing",
        "ANSWER: none",
        "  ANSWER: F3   ",
    ]
    return [{"text": t, "parsed": parse(t)} for t in cases]


if __name__ == "__main__":
    (WEB / "src" / "data").mkdir(parents=True, exist_ok=True)
    data = tasks()
    (WEB / "src" / "data" / "benchmark.server.json").write_text(json.dumps(data, indent=1) + "\n")
    (WEB / "src" / "data" / "results.json").write_text(json.dumps(results(), indent=1) + "\n")
    (WEB / "src" / "lib" / "eval").mkdir(parents=True, exist_ok=True)
    (WEB / "src" / "lib" / "eval" / "golden.json").write_text(json.dumps(golden(), indent=1) + "\n")
    figs = WEB / "public" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "runs" / "main" / "figures").glob("*.png"):
        shutil.copyfile(f, figs / f.name)
    print(len(data), Counter(t["tier"] for t in data), sum(1 for t in data if t["twinOf"]))
