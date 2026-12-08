import json
import re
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
BENCH = ROOT / "benchmark"
WEB = ROOT / "web"
REPORTS = ROOT / "reports"
VERSIONS = ("v1.1", "v1-extra")
LABEL = {
    "haiku": "Haiku",
    "luna": "Luna",
    "gemini": "Gemini",
    "gemma": "Gemma",
    "llama4": "Llama 4",
    "qwen": "Qwen",
}


def _read(path: Path):
    return json.loads(path.read_text())


def _row(rec: dict, image: str) -> dict:
    scene = rec["scene"]
    return {
        "id": rec["task_id"],
        "tier": rec["tier"],
        "twinOf": rec.get("twin_of"),
        "flip": rec.get("flip"),
        "questionType": rec.get("question_type", "reach"),
        "question": rec["question"],
        "answer": sorted(rec["answer"]),
        "params": rec["params"],
        "pHat": rec["p_hat"],
        "nFixtures": len(scene["fixtures"]),
        "nValves": len(scene["valves"]),
        "nOverpasses": len(scene["overpasses"]),
        "image": image,
    }


def tasks() -> list[dict]:
    out = []
    images = WEB / "public" / "benchmark"
    images.mkdir(parents=True, exist_ok=True)
    folders = [
        (t, p.parent)
        for t in ("easy", "frontier", "beyond")
        for p in sorted((BENCH / "v1" / t).glob("*/task.json"))
    ]
    folders += [
        ("twin", p.parent) for p in sorted((BENCH / "v1" / "frontier").glob("*/twin/task.json"))
    ]
    for _, folder in folders:
        rec = _read(folder / "task.json")
        shutil.copyfile(folder / "image.png", images / f"{rec['task_id']}.png")
        out.append(_row(rec, f"/benchmark/{rec['task_id']}.png"))
    return out


def versions() -> dict:
    out = {}
    for name in VERSIONS:
        base = BENCH / name
        man = _read(base / "manifest.json")
        dst = WEB / "public" / "benchmark" / name
        dst.mkdir(parents=True, exist_ok=True)
        folders = [p.parent for p in sorted(base.glob("*/*/task.json"))]
        folders += [p.parent for p in sorted(base.glob("*/*/twin/task.json"))]
        rows = []
        for folder in folders:
            rec = _read(folder / "task.json")
            shutil.copyfile(folder / "image.png", dst / f"{rec['task_id']}.png")
            rows.append(_row(rec, f"/benchmark/{name}/{rec['task_id']}.png"))
        assert len({r["id"] for r in rows}) == len(rows), f"duplicate ids in {name}"
        checks = man.get("checks", {})
        meta = {
            "gitCommit": man["git_commit"],
            "configSha256": man["config_sha256"],
            "checks": {k: v for k, v in checks.items() if not isinstance(v, list)},
            "mismatches": sum(
                len(v)
                for k, v in checks.items()
                if isinstance(v, list) and k.endswith("mismatches")
            ),
            "tiers": dict(Counter(r["tier"] for r in rows if r["twinOf"] is None)),
            "twins": sum(1 for r in rows if r["twinOf"]),
            "questionTypes": dict(Counter(r["questionType"] for r in rows)),
            "tierBasis": sorted(
                {
                    rec["tier_basis"]
                    for rec in (_read(f / "task.json") for f in folders)
                    if "tier_basis" in rec
                }
            ),
        }
        if name == "v1.1":
            meta["twinStrategy"] = man["twin_strategy"]
            meta["twinBand"] = man["twin_band"]
        out[name] = {
            "meta": meta,
            "rows": rows,
            "twinReaches": [
                {
                    k: t[k]
                    for k in (
                        "task_id",
                        "twin_id",
                        "flipped_valve",
                        "reach_base",
                        "reach_twin",
                        "answer_change",
                    )
                }
                for t in man.get("twins", [])
            ],
        }
    return out


def circuit() -> dict:
    dst = WEB / "public" / "circuit"
    dst.mkdir(parents=True, exist_ok=True)
    samples = []
    for name in ("easy", "mid", "hard"):
        shutil.copyfile(ROOT / "docs" / "media" / "circuit" / f"{name}.png", dst / f"{name}.png")
        samples.append({"name": name, "image": f"/circuit/{name}.png"})
    searched = (ROOT / "runs" / "circuit" / "fits.json").exists()
    return {
        "config": "config.circuit.yaml",
        "searched": searched,
        "samples": samples,
        "pilot": _read(ROOT / "runs" / "circuit" / "pilot.json"),
    }


def handcheck() -> list[dict]:
    rows = []
    for line in (REPORTS / "hand_check.md").read_text().splitlines():
        if not line.startswith("| ") or "task_id" in line or set(line) <= set("|- "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows.append({"id": cells[0], "tier": cells[1], "image": f"/benchmark/{cells[0]}.png"})
    key = _read(REPORTS / "hand_check_key.json")
    assert len(rows) == 10 and {r["id"] for r in rows} == set(key), (
        "hand check sheet and key differ"
    )
    dst = WEB / "public" / "handcheck"
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(REPORTS / "hand_check_key.json", dst / "key.json")
    return rows


def summary_audit() -> list[dict]:
    text = (REPORTS / "summary_check.md").read_text()
    sections = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        summary = next(
            line.strip()
            for line in body.splitlines()
            if line.strip() and not line.startswith("- [")
        )
        ids = re.findall(r"^- \[[ x]\] task ([0-9a-f]{16}) matches the image$", body, flags=re.M)
        sections.append({"class": name.strip(), "summary": summary, "tasks": ids})
    assert len(sections) == 3 and all(len(s["tasks"]) == 10 for s in sections), (
        "summary audit shape changed"
    )
    return sections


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


def comparison() -> dict:
    raw = _read(REPORTS / "comparison.json")
    rows = [{**r, "label": LABEL[r["alias"]]} for r in raw["rows"]]
    return {"notes": raw["notes"], "rows": rows}


def forms() -> dict:
    raw = _read(REPORTS / "model_forms.json")
    models = {}
    for alias, m in raw["models"].items():
        f = m["forms"]
        models[alias] = {
            "label": LABEL[alias],
            "run": m["run"],
            "nTrain": m["n_train"],
            "nHeldout": m["n_heldout"],
            "brier": {k: f[k]["heldout"]["brier"] for k in ("additive", "interaction", "spline")},
            "logLoss": {
                k: f[k]["heldout"]["log_loss"] for k in ("additive", "interaction", "spline")
            },
            "pairedVsAdditive": m["paired_brier_vs_additive"],
            "lrInteraction": m["lr_interaction_in_sample"],
            "differs": m["differs"],
            "verdict": m["verdict"],
        }
    return {"method": raw["method"], "verdict": raw["verdict"], "models": models}


def envelope() -> dict:
    raw = _read(REPORTS / "reliability_envelope.json")
    runs = {}
    for run, models in raw["runs"].items():
        runs[run] = {}
        for alias, m in models.items():
            settings = [
                {
                    "at": s["at"],
                    "automateCertified": s["automate_certified"],
                    "automateMaxPipes": s["automate_max_pipes"],
                    "frontierPipes": s["frontier_pipes"],
                    "regions": s["regions"],
                    "escalation": s["escalation"],
                    "targets": s["targets"],
                    "curve": s.get("curve"),
                }
                for s in m["settings"]
            ]
            runs[run][alias] = {
                "label": LABEL[alias],
                "coef": m["coef"],
                "nFit": m["n_fit"],
                "pipesRange": m["n_pipes_range"],
                "settings": settings,
            }
    return {
        "disclaimer": raw["disclaimer"],
        "method": raw["method"],
        "escalationNote": raw["escalation_note"],
        "runs": runs,
    }


def shared_holdout() -> dict:
    raw = _read(REPORTS / "shared_holdout.json")
    models = {
        alias: {
            "label": LABEL[alias],
            "n": m["n"],
            "correct": m["correct"],
            "accuracy": m["accuracy"],
            "wilson95": m["wilson"],
            "brierConstant": m["brier_constant"],
            "brier": m["own_fit"]["brier"],
            "parseFail": m["parse_fail"],
        }
        for alias, m in raw["models"].items()
    }
    return {
        "design": raw["design"],
        "points": raw["n_points"],
        "seed": raw["seed"],
        "models": models,
    }


def truncation() -> dict:
    raw = _read(REPORTS / "truncation_rerun.json")
    per = {
        a: {
            k: raw[a][k]
            for k in (
                "n",
                "correct",
                "parsed",
                "max_completion_tokens",
                "finish_reason",
                "cost_usd",
                "refit_matches_main_fits_json",
            )
        }
        for a in ("haiku", "luna")
    }
    return {"models": per, "maxTokens": raw["max_tokens"], "totalCostUsd": raw["total_cost_usd"]}


def mutation() -> dict:
    raw = _read(REPORTS / "mutation.json")
    cats: dict[str, dict] = {}
    for m in raw["mutants"]:
        c = cats.setdefault(m["category"], {"name": m["category"], "total": 0, "killed": 0})
        c["total"] += 1
        c["killed"] += int(m["killed"])
    return {
        "killed": raw["killed"],
        "total": raw["total"],
        "categories": list(cats.values()),
        "mutants": [
            {"name": m["name"], "category": m["category"], "killed": m["killed"]}
            for m in raw["mutants"]
        ],
    }


def results() -> dict:
    fits = {a: _read(ROOT / "runs" / "main" / a / "fits.json") for a in ("haiku", "luna")}
    manifest = _read(BENCH / "v1" / "manifest.json")
    lines = (REPORTS / "rejections.jsonl").read_text().splitlines()
    rej = Counter(json.loads(line)["kind"] for line in lines if line)
    attribution = _read(REPORTS / "attribution.json")
    rebuild = _read(REPORTS / "rebuild_check.json")
    metrics = _read(REPORTS / "metrics.json")
    answer = _read(REPORTS / "answer_check.json")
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
        "pilot": _read(REPORTS / "pilot.json"),
        "calibration": _read(REPORTS / "calibration.json"),
        "ablation": _read(REPORTS / "ablation.json"),
        "phrasing": {
            a: {k: v[k] for k in ("formal", "casual", "gap", "ci95", "p_value")}
            for a, v in _read(REPORTS / "phrasing.json").items()
        },
        "attribution": {
            a: {
                "exclusive": {k: v["count"] for k, v in d.items() if k != "consistent"},
                "consistent": {k: v["count"] for k, v in d["consistent"].items()},
            }
            for a, d in attribution.items()
        },
        "attributionSummaries": _read(REPORTS / "attribution_summaries.json"),
        "validators": {
            "answerCheck": answer,
            "rebuild": {k: rebuild[k] for k in ("n", "ok")},
            "blindBaseline": _read(REPORTS / "blind_baseline.json"),
            "mutation": mutation(),
            "rejections": dict(rej),
            "ocr": _read(REPORTS / "ocr_check.json"),
        },
        "metrics": metrics,
        "extra": extra(),
        "comparison": comparison(),
        "forms": forms(),
        "interaction": _read(REPORTS / "interaction.json"),
        "envelope": envelope(),
        "sweeps": _read(REPORTS / "sweeps.json"),
        "sharedHoldout": shared_holdout(),
        "truncation": truncation(),
        "spend": _read(REPORTS / "spend.json"),
        "circuit": circuit(),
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
    data_dir = WEB / "src" / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    data = tasks()
    (data_dir / "benchmark.server.json").write_text(json.dumps(data, indent=1) + "\n")
    (data_dir / "benchmark.versions.json").write_text(json.dumps(versions(), indent=1) + "\n")
    (data_dir / "handcheck.json").write_text(json.dumps(handcheck(), indent=1) + "\n")
    (data_dir / "summary_check.json").write_text(json.dumps(summary_audit(), indent=1) + "\n")
    (data_dir / "results.json").write_text(json.dumps(results(), indent=1) + "\n")
    (WEB / "src" / "lib" / "eval").mkdir(parents=True, exist_ok=True)
    (WEB / "src" / "lib" / "eval" / "golden.json").write_text(json.dumps(golden(), indent=1) + "\n")
    figs = WEB / "public" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "runs" / "main" / "figures").glob("*.png"):
        shutil.copyfile(f, figs / f.name)
    print(len(data), Counter(t["tier"] for t in data), sum(1 for t in data if t["twinOf"]))
