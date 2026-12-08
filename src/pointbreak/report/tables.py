import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import Config
from ..stats import wilson

REPORTS = Path("reports")
CROSSING = 0.3
NO_FRONTIER = "no frontier in tested range"
REJECTION_KINDS = {
    "Trivial-answer guard": "trivial_answer",
    "Label legibility": "illegible",
    "Twin validity": "twin_invalid",
}


def _json(path: Path):
    return json.loads(path.read_text())


def _need(path: Path) -> Path:
    if not path.exists():
        raise FileNotFoundError(path)
    return path


def _cell(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float):
        if value and abs(value) < 0.1:
            return f"{value:.2g}"
        return f"{value:.2f}".rstrip("0").rstrip(".")
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_cell(v) for v in value) + "]"
    return str(value)


def _link(path: Path) -> str:
    return f"[{path.name}]({path.as_posix()})"


def _table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def _pointbreaks(cfg: Config, run_dir: Path) -> str:
    rows = []
    for alias in cfg.vision_models():
        for pb in _json(run_dir / alias / "fits.json")["pointbreaks"]:
            at = pb["at"]
            if at["crossing_rate"] != CROSSING or at["degradation"] not in (0, 1):
                continue
            natural = NO_FRONTIER if pb["status"] == "no_frontier" else pb["natural"]
            rows.append(
                [alias, pb["dial"], at["degradation"], natural, pb["natural_ci95"], pb["status"]]
            )
    return _table(["Model", "Dial", "Degradation", "Pointbreak", "95% CI", "Status"], rows)


def _point(entry: dict | None) -> str:
    if entry is None or entry["natural"] is None:
        return "n/a"
    flags = sorted({v for v in (entry.get("flags") or {}).values() if v})
    text = f"{_cell(entry['natural'])} {_cell(entry['natural_ci95'])}"
    return f"{text} ({', '.join(flags)})" if flags else text


def _envelope(cfg: Config, run_dir: Path) -> str:
    models = _json(REPORTS / "reliability_envelope.json")["runs"].get(run_dir.name)
    if models is None:
        raise FileNotFoundError(run_dir)
    rows = []
    for alias, entry in sorted(models.items()):
        for setting in entry["settings"]:
            cells = [_point(setting["targets"][t]) for t in ("0.9", "0.75", "0.5")]
            rows.append([alias, setting["at"]["degradation"], *cells])
    return _table(["Model", "Degradation", "p = 0.9", "p = 0.75", "p = 0.5"], rows)


def _comparison(cfg: Config, run_dir: Path) -> str:
    rows = []
    for r in _json(REPORTS / "comparison.json")["rows"]:
        sh, env, cache = r["shared_holdout"] or {}, r["envelope"] or {}, r["cache"]
        targets = env.get("targets", {})
        rows.append(
            [
                r["alias"],
                r["family"],
                r["pinned_id"],
                _point(r["primary_pointbreak"]),
                r["primary_pointbreak"] and r["primary_pointbreak"]["ci_width"],
                sh.get("accuracy"),
                sh.get("wilson95"),
                sh.get("brier"),
                *(_point(targets.get(t)) for t in ("0.9", "0.75", "0.5")),
                cache["calls"],
                cache["usd"],
                r["parse_fail_rate"],
            ]
        )
    header = [
        "Model", "Family", "Pinned ID", "Pointbreak 95% CI", "CI width", "Shared accuracy",
        "Wilson 95%", "Brier", "p = 0.9", "p = 0.75", "p = 0.5", "Calls", "USD", "Parse fail",
    ]  # fmt: skip
    return _table(header, rows)


def _forms(cfg: Config, run_dir: Path) -> str:
    report = _json(REPORTS / "model_forms.json")
    rows = []
    for alias, m in sorted(report["models"].items()):
        held = {f: v["heldout"] for f, v in m["forms"].items()}
        rows.append(
            [
                alias,
                m["n_train"],
                m["n_heldout"],
                *(held[f] and held[f]["brier"] for f in ("additive", "interaction", "spline")),
                m["lr_interaction_in_sample"]["p_value"],
                m["verdict"],
            ]
        )
    header = [
        "Model", "n train", "n held-out", "Brier additive", "Brier interaction", "Brier spline",
        "LR p (interaction)", "Verdict",
    ]  # fmt: skip
    return _table(header, rows)


def _pilot(cfg: Config, run_dir: Path) -> str:
    rows = []
    for alias, tiers in sorted(_json(REPORTS / "pilot.json").items()):
        for tier, s in sorted(tiers.items()):
            if isinstance(s, dict):
                k = round(s["accuracy"] * s["n"])
                rows.append([alias, tier, s["n"], s["accuracy"], list(wilson(k, s["n"]))])
    return _table(["Model", "Tier", "n", "Accuracy", "Wilson 95%"], rows)


def _ablation(cfg: Config, run_dir: Path) -> str:
    rows = [
        [arm, alias, s["n"], s["accuracy"], s["wilson"]]
        for arm, models in sorted(_json(REPORTS / "ablation.json").items())
        for alias, s in sorted(models.items())
    ]
    return _table(["Arm", "Model", "n", "Accuracy", "Wilson 95%"], rows)


def _attribution(cfg: Config, run_dir: Path) -> str:
    rows = [
        [alias, name, c["count"]]
        for alias, classes in sorted(_json(REPORTS / "attribution.json").items())
        for name, c in sorted(classes.items())
        if name != "consistent"
    ]
    return _table(["Model", "Class", "Count"], rows)


def _phrasing(cfg: Config, run_dir: Path) -> str:
    rows = [
        [alias, s["formal"], s["casual"], s["gap"], s["ci95"], s["p_value"]]
        for alias, s in sorted(_json(REPORTS / "phrasing.json").items())
    ]
    return _table(["Model", "Formal", "Casual", "Gap", "95% CI", "p-value"], rows)


def _per_alias(report: dict, key: str) -> str:
    return ", ".join(f"{alias}: {_cell(s[key])}" for alias, s in sorted(report.items()))


def _validators(cfg: Config, run_dir: Path) -> str:
    answer = REPORTS / "answer_check.json"
    rebuild = REPORTS / "rebuild_check.json"
    blind = REPORTS / "blind_baseline.json"
    calibration = REPORTS / "calibration.json"
    rejections = REPORTS / "rejections.jsonl"
    hand = _need(REPORTS / "hand_check.md")
    metrics_path = REPORTS / "metrics.json"
    mutation_path = REPORTS / "mutation.json"
    test_log = _need(REPORTS / "test_log.txt")

    kinds = [json.loads(line)["kind"] for line in rejections.read_text().splitlines() if line]
    rows = [["Answer independence", _json(answer)["ok"], _link(answer)]]
    rows += [
        [name, f"{kinds.count(kind)} rejected", _link(rejections)]
        for name, kind in REJECTION_KINDS.items()
    ]
    rows += [
        ["Blind baseline", "flagged " + _per_alias(_json(blind), "flagged"), _link(blind)],
        ["Rebuild hashes", _json(rebuild)["ok"], _link(rebuild)],
        ["Hand check", "n/a", _link(hand)],
        [
            "Holdout calibration",
            "Brier " + _per_alias(_json(calibration), "brier"),
            _link(calibration),
        ],
    ]
    metrics = _json(metrics_path)
    for alias in cfg.vision_models():
        calls = run_dir / alias / "calls.parquet"
        fails = int(pd.read_parquet(calls, columns=["parse_fail"])["parse_fail"].sum())
        m = metrics[alias]
        outcome = f"{m['calls']} calls, {_cell(m['usd'])} USD, {fails} parse failures"
        rows.append([f"Calls {alias}", outcome, f"{_link(metrics_path)}, {_link(calls)}"])
    mutation = _json(mutation_path)
    rows.append(
        ["Mutation", f"{mutation['killed']} of {mutation['total']} killed", _link(mutation_path)]
    )
    rows.append(["Test log", "n/a", _link(test_log)])
    return _table(["Validator", "Outcome", "Evidence"], rows)


def _tasks(cfg: Config, run_dir: Path) -> str:
    root = Path("benchmark") / cfg.emit.version
    _need(root / "manifest.json")
    aliases = cfg.vision_models()
    rows = []
    for tier, k in cfg.emit.readme_tasks.items():
        ids = sorted(p.name for p in (root / tier).iterdir() if p.is_dir())
        rng = np.random.default_rng(cfg.global_seed)
        for task_id in sorted(rng.permutation(ids)[:k]):
            path = root / tier / task_id / "task.json"
            p_hat = _json(path)["p_hat"]
            rows.append([tier, task_id, *(p_hat.get(a) for a in aliases), _link(path)])
    return _table(["Tier", "Task", *(f"p_hat {a}" for a in aliases), "File"], rows)


BLOCKS = {
    "pointbreaks": _pointbreaks,
    "envelope": _envelope,
    "comparison": _comparison,
    "forms": _forms,
    "pilot": _pilot,
    "ablation": _ablation,
    "attribution": _attribution,
    "phrasing": _phrasing,
    "validators": _validators,
    "tasks": _tasks,
}


def fill_readme(cfg: Config, run_dir: Path, readme: Path = Path("README.md")) -> None:
    text = readme.read_text()
    for name, build in BLOCKS.items():
        pattern = re.compile(f"(<!-- table:{name} -->).*?(<!-- /table:{name} -->)", re.DOTALL)
        if not pattern.search(text):
            continue
        try:
            body = build(cfg, run_dir)
        except FileNotFoundError:
            continue
        text = pattern.sub(lambda m: f"{m[1]}\n{body}\n{m[2]}", text, count=1)
    readme.write_text(text)
