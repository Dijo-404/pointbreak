import json
from pathlib import Path

import numpy as np
import pandas as pd

from pointbreak.config import load_config
from pointbreak.search.irt import build_responses, fit_2pl, run

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


def write_task(root: Path, tier: str, task_id: str) -> Path:
    folder = root / "benchmark/v1" / tier / task_id
    folder.mkdir(parents=True)
    (folder / "task.json").write_text(json.dumps({"task_id": task_id}))
    return folder


def write_calls(root: Path, alias: str, rows: list[tuple[str, int, bool]]) -> None:
    folder = root / "runs/main" / alias
    folder.mkdir(parents=True)
    frame = pd.DataFrame(
        [
            {"model": alias, "task_id": t, "index": i, "correct": c, "phase": "sobol"}
            for t, i, c in rows
        ]
    )
    frame.to_parquet(folder / "calls.parquet")


def test_build_responses_drops_twins_gaps_and_duplicates(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    write_task(tmp_path, "easy", "a")
    twin = write_task(tmp_path, "frontier", "b") / "twin"
    twin.mkdir()
    (twin / "task.json").write_text(json.dumps({"task_id": "b_twin"}))
    write_task(tmp_path, "beyond", "c")
    write_calls(
        tmp_path,
        "haiku",
        [("a", 0, True), ("b", 1, False), ("b", 5, True), ("c", 2, True), ("b_twin", 3, True)],
    )
    write_calls(tmp_path, "luna", [("a", 0, False), ("b", 1, True), ("b_twin", 2, True)])

    rows = build_responses(load_config(CONFIG), "main")

    assert rows == [
        {"subject_id": "haiku", "item_id": "a", "response": 1},
        {"subject_id": "luna", "item_id": "a", "response": 0},
        {"subject_id": "haiku", "item_id": "b", "response": 0},
        {"subject_id": "luna", "item_id": "b", "response": 1},
    ]


def test_fit_recovers_known_difficulty_order():
    rng = np.random.default_rng(0)
    true_b = np.array([-2.5, -1.5, -0.5, 0.5, 1.5, 2.5])
    theta = rng.normal(size=1000)
    rows = []
    for s, t in enumerate(theta):
        for i, b in enumerate(true_b):
            p = 1 / (1 + np.exp(-(t - b)))
            rows.append(
                {"subject_id": f"m{s:04d}", "item_id": f"i{i}", "response": int(rng.random() < p)}
            )
    fitted = fit_2pl(rows)

    assert list(fitted) == [f"i{i}" for i in range(6)]
    assert np.all(np.diff([fitted[f"i{i}"] for i in range(6)]) > 0)


def test_run_writes_report_with_finite_difficulty(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ids = [f"t{i}" for i in range(6)]
    for i, task_id in enumerate(ids):
        write_task(tmp_path, ["easy", "frontier", "beyond"][i % 3], task_id)
    rng = np.random.default_rng(1)
    for alias in ["haiku", "luna"]:
        write_calls(
            tmp_path,
            alias,
            [(t, i, bool(rng.random() < 0.5 + 0.1 * i)) for i, t in enumerate(ids)],
        )

    result = run(load_config(CONFIG), "main")

    assert set(result) == set(ids)
    assert all(isinstance(v, float) and np.isfinite(v) for v in result.values())
    written = json.loads((tmp_path / "reports/irt.json").read_text())
    assert written == result
