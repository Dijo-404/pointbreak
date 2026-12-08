from pathlib import Path

import pytest
from typer.testing import CliRunner

from pointbreak import families
from pointbreak.checks import answer, blind, calibration, rebuild, truncation
from pointbreak.checks import run as run_module
from pointbreak.cli import app
from pointbreak.config import load_config
from pointbreak.harness.types import Mode

ROOT = Path(__file__).parents[1]
PASSING_ANSWER = {
    "ok": True,
    "checked": 80,
    "mismatches": [],
    "independent": {"checked": 80, "mismatches": [], "ok": True},
}


class Family:
    def validate(self, task):
        return []


class Task:
    task_id = "t"


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def stages(cfg, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "benchmark" / cfg.emit.version).mkdir(parents=True)
    monkeypatch.setattr(rebuild, "rebuild_check", lambda cfg, n: {"ok": True})
    monkeypatch.setattr(rebuild, "rebuild_points", lambda cfg, n: [(5000, (0.5,))])
    monkeypatch.setattr(answer, "answer_check", lambda cfg, path: dict(PASSING_ANSWER))
    monkeypatch.setattr(blind, "blind_baseline", lambda cfg, alias, mode: {"flagged": False})
    monkeypatch.setattr(calibration, "calibration", lambda cfg, run: {})
    monkeypatch.setattr(truncation, "run_truncation", lambda cfg, run: {})
    monkeypatch.setattr(families, "load_family", lambda cfg: Family())
    monkeypatch.setattr(run_module, "build_task", lambda *args: Task())
    return monkeypatch


def test_all_stages_passing_is_ok(cfg, stages):
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is True
    assert summary["failed"] == []


def test_rebuild_failure(cfg, stages):
    stages.setattr(rebuild, "rebuild_check", lambda cfg, n: {"ok": False})
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["rebuild"]


def test_answer_failure(cfg, stages):
    stages.setattr(answer, "answer_check", lambda cfg, path: {**PASSING_ANSWER, "ok": False})
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["answer", "independent"]


def test_independent_solver_failure(cfg, stages):
    failing = {"checked": 80, "mismatches": ["t"], "ok": False}
    stages.setattr(
        answer, "answer_check", lambda cfg, path: {**PASSING_ANSWER, "independent": failing}
    )
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["independent"]


def test_missing_independent_result_fails_closed(cfg, stages):
    stages.setattr(
        answer, "answer_check", lambda cfg, path: {"ok": True, "checked": 1, "mismatches": []}
    )
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["independent"]


def test_skipped_answer_fails_closed(cfg, stages, tmp_path):
    (tmp_path / "benchmark" / cfg.emit.version).rmdir()
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["skipped"] == ["answer", "calibration"]
    assert summary["failed"] == ["answer", "independent"]


def test_one_flagged_blind_model_fails(cfg, stages):
    flagged = cfg.vision_models()[-1]
    stages.setattr(blind, "blind_baseline", lambda cfg, alias, mode: {"flagged": alias == flagged})
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["blind"]


def test_family_validation_failure(cfg, stages, tmp_path):
    stages.setattr(Family, "validate", lambda self, task: ["label too small"])
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is False
    assert summary["failed"] == ["validate"]
    assert summary["validate"] == {"t": ["label too small"]}


def test_calibration_is_informational(cfg, stages, tmp_path):
    (tmp_path / "runs" / "main").mkdir(parents=True)
    stages.setattr(calibration, "calibration", lambda cfg, run: {"brier": 1.0})
    summary = run_module.run_all(cfg, "main", Mode.replay)
    assert summary["ok"] is True
    assert summary["calibration"] == {"brier": 1.0}


@pytest.mark.parametrize(("ok", "code"), [(True, 0), (False, 1)])
def test_validate_command_exit_code(stages, ok, code):
    stages.setattr(run_module, "run_all", lambda cfg, run, mode: {"ok": ok})
    result = CliRunner().invoke(app, ["validate", "--config", str(ROOT / "config.yaml")])
    assert result.exit_code == code
