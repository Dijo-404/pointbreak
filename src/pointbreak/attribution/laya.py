import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from ..config import Config
from ..families.pipenet.prompt import FORMAL_QUESTION
from ..harness.types import Mode
from ..phrasing.templates import load_templates

MODEL_ID = "convaiinnovations/laya"
REVISION = "ed6524f5ce8961e6b8dbd25004fa9b8ac8e80ec5"
CAVEAT = (
    "Laya's probabilities are not calibrated (model authors). Agreement with the "
    "deterministic classes is an auxiliary check, not validation by Laya."
)
CAP = 100
CONFIDENT = 0.9
REPORT = Path("reports/laya_checks.json")
ATTRIBUTION = Path("reports/attribution.json")
CACHE = Path("cache/responses.db")
CLASS_QUESTIONS = {
    "crossing_as_joint": "Does the reasoning treat a crossing as a joint?",
    "valve_ignored": "Does the reasoning treat every valve as open?",
    "valve_misread": "Does the reasoning read at least one valve in the wrong state?",
    "label_error": "Does the reasoning get exactly one fixture label wrong?",
}


def _predictor():
    try:
        from laya import Agent
    except ImportError as exc:
        raise ImportError("install the laya extra (uv sync --extra laya)") from exc
    # Agent, not Router: the Router may route to the multilingual or vega checkpoints
    return Agent(MODEL_ID, revision=REVISION, device="cpu")


def _ask(predictor, state: str, questions: dict[str, str]) -> dict[str, tuple[str, float]]:
    spec = {name: {"type": "noul", "instructions": text} for name, text in questions.items()}
    answers = predictor.predict(state, spec)["answers"]
    out = {}
    for name in questions:
        p_yes = float(answers[name]["noul"])
        out[name] = ("yes", p_yes) if p_yes >= 0.5 else ("no", 1 - p_yes)
    return out


def _labels(attribution: dict, alias: str) -> dict[str, str]:
    return {
        task_id: name
        for name, entry in attribution[alias].items()
        if name != "consistent"
        for task_id in entry["task_ids"]
    }


def _wrong(calls: pd.DataFrame) -> pd.DataFrame:
    wrong = calls[~calls["correct"].astype(bool) & ~calls["parse_fail"].astype(bool)]
    return wrong.sort_values("task_id").head(CAP)


def _failure_checks(predictor, cfg: Config, run: str) -> list[dict]:
    attribution = json.loads(ATTRIBUTION.read_text())
    checks = []
    with closing(sqlite3.connect(CACHE)) as conn:
        for alias in cfg.vision_models():
            labels = _labels(attribution, alias)
            calls = pd.read_parquet(Path("runs") / run / alias / "calls.parquet")
            for row in _wrong(calls).itertuples():
                task_id = row.task_id
                if task_id not in labels:
                    raise ValueError(f"{alias} task {task_id} missing from {ATTRIBUTION}")
                found = conn.execute(
                    "SELECT response FROM responses WHERE model = ? AND task_id = ? "
                    "ORDER BY created_at LIMIT 1",
                    (cfg.models[alias].id, task_id),
                ).fetchone()
                if found is None:
                    raise ValueError(f"no cached response for {alias} task {task_id}")
                answers = _ask(predictor, found[0], CLASS_QUESTIONS)
                for kind, (answer, probability) in answers.items():
                    checks.append(
                        {
                            "kind": kind,
                            "task_id": task_id,
                            "alias": alias,
                            "answer": answer,
                            "probability": probability,
                            "label": labels[task_id],
                        }
                    )
    return checks


def _phrasing_checks(predictor) -> list[dict]:
    checks = []
    for template in load_templates():
        questions = {
            f"phrasing:{template.id}": f"Does this text ask the same question as: {FORMAL_QUESTION}"
        }
        ((kind, (answer, probability)),) = _ask(predictor, template.text, questions).items()
        checks.append(
            {
                "kind": kind,
                "task_id": None,
                "alias": None,
                "answer": answer,
                "probability": probability,
                "label": None,
            }
        )
    return checks


def _agreement(checks: list[dict]) -> dict:
    out = {}
    for kind in CLASS_QUESTIONS:
        rows = [c for c in checks if c["kind"] == kind]
        out[kind] = (
            sum((c["answer"] == "yes") == (c["label"] == kind) for c in rows) / len(rows)
            if rows
            else None
        )
    return out


def _calibration(checks: list[dict]) -> dict:
    rows = [c for c in checks if c["label"] is not None and c["probability"] >= CONFIDENT]
    hits = sum((c["answer"] == "yes") == (c["label"] == c["kind"]) for c in rows)
    return {
        "id": MODEL_ID,
        "revision": REVISION,
        "caveat": CAVEAT,
        "n": len(rows),
        "accuracy": hits / len(rows) if rows else None,
    }


def _report(checks: list[dict]) -> dict:
    flagged = [
        c["kind"]
        for c in checks
        if c["task_id"] is None and (c["answer"] == "no" or c["probability"] < 0.5)
    ]
    return {
        "model": {"id": MODEL_ID, "revision": REVISION},
        "checks": checks,
        "flagged": flagged,
        "agreement": _agreement(checks),
        "calibration": _calibration(checks),
    }


def run_laya(cfg: Config, run: str, mode: Mode) -> dict:
    if mode == Mode.replay:
        checks = json.loads(REPORT.read_text())["checks"]
    else:
        predictor = _predictor()
        checks = _failure_checks(predictor, cfg, run) + _phrasing_checks(predictor)
    report = _report(checks)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report
