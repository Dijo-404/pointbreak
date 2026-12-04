import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from pointbreak.config import load_config
from pointbreak.report import run as report_run
from pointbreak.report.tables import BLOCKS, _cell, fill_readme

CFG = load_config(Path(__file__).parents[1] / "config.yaml")
RUN_DIR = Path("runs/main")
TIER_SIZES = {"easy": 5, "frontier": 6, "beyond": 4}


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def _pointbreak(degradation, natural, ci, status="ok", crossing=0.3):
    return {
        "dial": "n_pipes",
        "at": {"crossing_rate": crossing, "degradation": degradation},
        "x_star": None if natural is None else 0.4,
        "natural": natural,
        "ci95": None if ci is None else [0.3, 0.5],
        "natural_ci95": ci,
        "status": status,
    }


def _block(text: str, name: str) -> str:
    return re.search(f"<!-- table:{name} -->(.*?)<!-- /table:{name} -->", text, re.DOTALL)[1]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    markers = "\n\n".join(f"<!-- table:{n} -->\nold\n<!-- /table:{n} -->" for n in BLOCKS)
    Path("README.md").write_text(f"# Title\n\n{markers}\n\nTail\n")

    fits = {
        "haiku": [
            _pointbreak(0.0, 24.5, [20.25, 28.75]),
            _pointbreak(1.0, None, None, "no_frontier"),
            _pointbreak(0.0, 99.0, [1.0, 2.0], crossing=0.0),
        ],
        "luna": [
            _pointbreak(0.0, 31.5, [27.5, 36.5]),
            _pointbreak(1.0, 52.5, [40.5, 70.5]),
            _pointbreak(1.0, 1500.0, [1234.5, 2000.0], "out_of_range"),
        ],
    }
    for alias in CFG.vision_models():
        _write(RUN_DIR / alias / "fits.json", {"model": alias, "pointbreaks": fits[alias]})
        pd.DataFrame(
            {"parse_fail": [True, False, True] if alias == "haiku" else [False]}
        ).to_parquet(RUN_DIR / alias / "calls.parquet")

    _write(
        Path("reports/pilot.json"),
        {
            "haiku": {
                "easy": {"n": 5, "accuracy": 1.0},
                "hard": {"n": 5, "accuracy": 0.4},
                "flat": True,
            },
            "luna": {
                "easy": {"n": 5, "accuracy": 0.8},
                "hard": {"n": 5, "accuracy": 0.2},
                "wide": {"n": 100, "accuracy": 0.29},
                "flat": False,
            },
        },
    )
    _write(
        Path("reports/ablation.json"),
        {
            arm: {"haiku": {"n": 30, "accuracy": 0.5, "wilson": [0.33, 0.67]}}
            for arm in ("vision", "text", "code")
        },
    )
    _write(
        Path("reports/attribution.json"),
        {
            "haiku": {
                "valve": {"count": 7, "task_ids": []},
                "crossing": {"count": 3, "task_ids": []},
                "consistent": {"valve": {"count": 99, "task_ids": []}},
            },
        },
    )
    _write(
        Path("reports/phrasing.json"),
        {
            "haiku": {
                "formal": 0.6,
                "casual": 0.45,
                "gap": 0.15,
                "ci95": [0.05, 0.25],
                "p_value": 0.012,
            },
        },
    )
    _write(Path("reports/answer_check.json"), {"ok": True, "checked": 60, "mismatches": []})
    _write(Path("reports/rebuild_check.json"), {"ok": False, "n": 20, "tasks": []})
    _write(
        Path("reports/blind_baseline.json"),
        {
            "haiku": {"n": 30, "accuracy": 0.05, "flagged": False},
            "luna": {"n": 30, "accuracy": 0.2, "flagged": True},
        },
    )
    _write(
        Path("reports/calibration.json"),
        {
            "haiku": {"n": 24, "brier": 0.125, "bins": []},
            "luna": {"n": 24, "brier": 0.25, "bins": []},
        },
    )
    kinds = [
        "trivial_answer",
        "trivial_answer",
        "illegible",
        "twin_invalid",
        "twin_invalid",
        "twin_invalid",
    ]
    Path("reports/rejections.jsonl").write_text(
        "".join(json.dumps({"kind": k, "task_id": None, "detail": ""}) + "\n" for k in kinds)
    )
    Path("reports/hand_check.md").write_text("| task |\n")
    _write(
        Path("reports/metrics.json"),
        {
            "haiku": {"calls": 170, "usd": 0.75, "parse_fail": 5},
            "luna": {"calls": 160, "usd": 1.5, "parse_fail": 0},
        },
    )
    _write(Path("reports/mutation.json"), {"ok": False, "killed": 9, "total": 10, "mutants": []})
    Path("reports/test_log.txt").write_text("passed\n")

    root = Path("benchmark") / CFG.emit.version
    _write(root / "manifest.json", {})
    for tier, size in TIER_SIZES.items():
        for i in range(size):
            _write(
                root / tier / f"{tier}{i}" / "task.json", {"p_hat": {"haiku": i / 10, "luna": 0.5}}
            )
    return tmp_path


def test_pointbreaks(repo):
    fill_readme(CFG, RUN_DIR)
    block = _block(Path("README.md").read_text(), "pointbreaks")
    assert "| haiku | n_pipes | 0 | 24.5 | [20.25, 28.75] | ok |" in block
    assert "| haiku | n_pipes | 1 | no frontier in tested range | n/a | no_frontier |" in block
    assert "| luna | n_pipes | 1 | 52.5 | [40.5, 70.5] | ok |" in block
    assert "| luna | n_pipes | 1 | 1500 | [1234.5, 2000] | out_of_range |" in block
    assert "99" not in block
    assert block.index("haiku") < block.index("luna")


def test_pilot_ablation_attribution_phrasing(repo):
    fill_readme(CFG, RUN_DIR)
    text = Path("README.md").read_text()
    pilot = _block(text, "pilot")
    assert "| haiku | hard | 5 | 0.4 | [0.12, 0.77] |" in pilot
    assert "| luna | easy | 5 | 0.8 |" in pilot
    assert "| luna | wide | 100 | 0.29 | [0.21, 0.39] |" in pilot
    ablation = _block(text, "ablation")
    for arm in ("vision", "text", "code"):
        assert f"| {arm} | haiku | 30 | 0.5 | [0.33, 0.67] |" in ablation
    attribution = _block(text, "attribution")
    assert "| haiku | valve | 7 |" in attribution
    assert "| haiku | crossing | 3 |" in attribution
    assert "99" not in attribution
    assert "| haiku | 0.6 | 0.45 | 0.15 | [0.05, 0.25] | 0.012 |" in _block(text, "phrasing")


def test_validators(repo):
    fill_readme(CFG, RUN_DIR)
    block = _block(Path("README.md").read_text(), "validators")
    assert (
        "| Answer independence | true | [answer_check.json](reports/answer_check.json) |" in block
    )
    assert "| Trivial-answer guard | 2 rejected |" in block
    assert "| Label legibility | 1 rejected |" in block
    assert "| Twin validity | 3 rejected |" in block
    assert "| Blind baseline | flagged haiku: false, luna: true |" in block
    assert "| Rebuild hashes | false |" in block
    assert "| Hand check | n/a | [hand_check.md](reports/hand_check.md) |" in block
    assert "| Holdout calibration | Brier haiku: 0.12, luna: 0.25 |" in block
    assert "| Calls haiku | 170 calls, 0.75 USD, 2 parse failures |" in block
    assert "| Calls luna | 160 calls, 1.5 USD, 0 parse failures |" in block
    assert "| Mutation | 9 of 10 killed |" in block
    assert "[test_log.txt](reports/test_log.txt)" in block


def test_tasks(repo):
    fill_readme(CFG, RUN_DIR)
    block = _block(Path("README.md").read_text(), "tasks")
    rows = [line for line in block.splitlines() if line.startswith("| ") and "/" in line]
    assert len(rows) == sum(CFG.emit.readme_tasks.values())
    order = []
    for tier, k in CFG.emit.readme_tasks.items():
        ids = sorted(f"{tier}{i}" for i in range(TIER_SIZES[tier]))
        chosen = sorted(np.random.default_rng(CFG.global_seed).permutation(ids)[:k])
        order += chosen
        for task_id in chosen:
            path = f"benchmark/{CFG.emit.version}/{tier}/{task_id}/task.json"
            p = int(task_id.removeprefix(tier)) / 10
            assert f"| {tier} | {task_id} | {p:g} | 0.5 | [task.json]({path}) |" in block
    assert [row.split(" | ")[1] for row in rows] == order


def test_missing_source_leaves_block(repo):
    before = _block(Path("README.md").read_text(), "validators")
    Path("reports/mutation.json").unlink()
    Path("reports/phrasing.json").unlink()
    fill_readme(CFG, RUN_DIR)
    text = Path("README.md").read_text()
    assert _block(text, "validators") == before
    assert _block(text, "phrasing") == "\nold\n"
    assert _block(text, "pilot") != "\nold\n"


def test_idempotent(repo):
    fill_readme(CFG, RUN_DIR)
    first = Path("README.md").read_bytes()
    fill_readme(CFG, RUN_DIR)
    assert Path("README.md").read_bytes() == first
    assert first.startswith(b"# Title\n") and first.endswith(b"Tail\n")


def test_missing_marker(repo):
    text = Path("README.md").read_text().replace("<!-- /table:pilot -->", "")
    Path("README.md").write_text(text)
    fill_readme(CFG, RUN_DIR)
    after = Path("README.md").read_text()
    assert "<!-- table:pilot -->\nold\n" in after
    assert "| haiku | valve | 7 |" in after


def test_run_report_order(monkeypatch):
    calls = []
    for name in ("accuracy_figure", "contour_figure", "reliability_figure", "fill_readme"):
        monkeypatch.setattr(
            report_run, name, lambda cfg, run_dir, n=name: calls.append((n, run_dir))
        )
    report_run.run_report(CFG, "main")
    assert calls == [
        ("accuracy_figure", RUN_DIR),
        ("contour_figure", RUN_DIR),
        ("reliability_figure", RUN_DIR),
        ("fill_readme", RUN_DIR),
    ]


def test_small_values_keep_two_significant_figures():
    assert _cell(0.0123) == "0.012"
    assert _cell(0.0004) == "0.0004"
    assert _cell(0.0) == "0"
    assert _cell(0.125) == "0.12"
