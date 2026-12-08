import json
import sqlite3
from pathlib import Path

from pointbreak.config import load_config
from pointbreak.report import compare, tables


def test_primary_takes_clean_degradation_and_width():
    fits = {
        "pointbreaks": [
            {"dial": "n_pipes", "at": {"crossing_rate": 0.3, "degradation": 1.0},
             "natural": 9.0, "natural_ci95": [1.0, 2.0], "status": "ok"},
            {"dial": "n_pipes", "at": {"crossing_rate": 0.3, "degradation": 0.0},
             "natural": 40.0, "natural_ci95": [30.0, 52.5], "status": "ok"},
        ]
    }  # fmt: skip
    assert compare._primary(fits, 0.3) == {
        "natural": 40.0,
        "natural_ci95": [30.0, 52.5],
        "ci_width": 22.5,
        "status": "ok",
    }
    assert compare._primary(fits, 0.5) is None


def test_cache_sums_cost_for_one_model_id(tmp_path, monkeypatch):
    db = tmp_path / "responses.db"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE responses (key TEXT, model TEXT, usage_json TEXT)")
        conn.executemany(
            "INSERT INTO responses VALUES (?, ?, ?)",
            [("1", "a/x", '{"cost": 0.5}'), ("2", "a/x", '{"cost": 0.25}'), ("3", "b/y", "{}")],
        )
    monkeypatch.setattr(compare, "CACHE", db)
    assert compare._cache("a/x") == {"calls": 2, "usd": 0.75}
    assert compare._cache(None) == {"calls": None, "usd": None}


def test_unknown_alias_gets_a_row_with_nulls(tmp_path, monkeypatch):
    monkeypatch.setattr(compare, "CACHE", tmp_path / "missing.db")
    row = compare.row("ghost", None)
    assert row["pinned_id"] is None and row["primary_pointbreak"] is None
    assert row["shared_holdout"] is None and row["envelope"] is None
    assert row["parse_fail_rate"] is None and row["cache"] == {"calls": None, "usd": None}


def test_comparison_and_forms_blocks_render_one_row_per_model(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "reports").mkdir()
    row = {
        "alias": "m1",
        "family": "acme",
        "pinned_id": "acme/m1",
        "primary_pointbreak": {"natural": 40.0, "natural_ci95": [30.0, 50.0], "ci_width": 20.0},
        "shared_holdout": {"accuracy": 0.5, "wilson95": [0.3, 0.7], "brier": 0.2},
        "envelope": {
            "targets": {
                "0.9": {
                    "natural": 12.0,
                    "natural_ci95": [8.0, 20.0],
                    "flags": {"lower": "below_range"},
                }
            }
        },
        "cache": {"calls": 3, "usd": 0.5},
        "parse_fail_rate": 0.0,
    }
    forms = {
        "n_train": 144,
        "n_heldout": 64,
        "forms": {
            "additive": {"heldout": {"brier": 0.1}},
            "interaction": {"heldout": None},
            "spline": {"heldout": {"brier": 0.2}},
        },
        "lr_interaction_in_sample": {"p_value": 0.5},
        "verdict": "cannot tell forms apart",
    }
    (tmp_path / "reports" / "comparison.json").write_text(json.dumps({"rows": [row]}))
    (tmp_path / "reports" / "model_forms.json").write_text(json.dumps({"models": {"m1": forms}}))
    cfg = load_config(Path(__file__).resolve().parents[1] / "config.yaml")
    comparison = tables._comparison(cfg, Path("runs/main"))
    assert comparison.count("| m1 |") == 1 and "(below_range)" in comparison
    forms_block = tables._forms(cfg, Path("runs/main"))
    assert forms_block.count("| m1 |") == 1 and "cannot tell forms apart" in forms_block
