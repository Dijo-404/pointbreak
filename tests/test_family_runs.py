from pathlib import Path

import pandas as pd
import pytest

from pointbreak.config import load_config
from pointbreak.emit.run import run_emit
from pointbreak.search.loop import _has, read_calls, run_search
from test_loop import CONFIG, cfg, evaluator, log  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
CIRCUIT = ROOT / "config.circuit.yaml"


def circuit_cfg(base):
    return base.model_copy(update={"family": "circuit"})


def test_paths_follow_the_family():
    pipenet = load_config(CONFIG)
    assert (pipenet.run_name(), pipenet.benchmark_dir(), pipenet.pilot_report()) == (
        "main",
        Path("benchmark/v1"),
        Path("reports/pilot.json"),
    )
    circuit = load_config(CIRCUIT)
    assert (circuit.run_name(), circuit.benchmark_dir(), circuit.pilot_report()) == (
        "circuit",
        Path("benchmark/circuit-v1"),
        Path("reports/pilot.circuit.json"),
    )
    assert circuit.run_name("mine") == "mine"


def test_default_run_does_not_reuse_pipenet_calls(cfg, tmp_path):  # noqa: F811
    run_search(cfg, "fake", "main", evaluator([]), root=tmp_path)
    seen = []
    circuit = circuit_cfg(cfg)
    run_search(circuit, "fake", circuit.run_name(), evaluator(seen), root=tmp_path)
    assert seen, "circuit search must score its own calls"
    circuit_frame = pd.read_parquet(tmp_path / "circuit" / "fake" / "calls.parquet")
    assert set(circuit_frame["family"]) == {"circuit"}


def test_search_refuses_calls_from_another_family(cfg, tmp_path):  # noqa: F811
    run_search(cfg, "fake", "main", evaluator([]), root=tmp_path)
    with pytest.raises(ValueError, match="config family is 'circuit'"):
        run_search(circuit_cfg(cfg), "fake", "main", evaluator([]), root=tmp_path)


def test_has_counts_only_its_own_family():
    frame = pd.DataFrame(
        [{"family": "pipenet", "phase": "sobol", "round": 0}],
    )
    assert _has(frame, "pipenet", "sobol", 0)
    assert not _has(frame, "circuit", "sobol", 0)


def test_legacy_calls_without_family_are_pipenet(tmp_path):
    path = tmp_path / "calls.parquet"
    pd.DataFrame({"phase": ["sobol"], "round": [0]}).to_parquet(path)
    assert read_calls(path, "pipenet")["family"].tolist() == ["pipenet"]
    with pytest.raises(ValueError, match="config family is 'circuit'"):
        read_calls(path, "circuit")


def test_emit_refuses_fits_from_another_family(cfg, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.chdir(tmp_path)
    circuit = circuit_cfg(cfg)
    for alias in circuit.vision_models():
        folder = tmp_path / "runs" / "main" / alias
        folder.mkdir(parents=True)
        pd.DataFrame({"family": ["pipenet"], "phase": ["sobol"], "round": [0]}).to_parquet(
            folder / "calls.parquet"
        )
        (folder / "fits.json").write_text("{}")
    with pytest.raises(ValueError, match="config family is 'circuit'"):
        run_emit(circuit, "main", circuit.emit.reference, tmp_path / "out")
