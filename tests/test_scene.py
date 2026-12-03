import json
import re
import shutil
from pathlib import Path

import numpy as np
import pytest

import pointbreak.families.pipenet.scene as scene_module
from pointbreak.families.pipenet.answer import reachable as real_reachable
from pointbreak.families.pipenet.scene import sample_scene
from pointbreak.families.pipenet.schema import Scene

ROOT = Path(__file__).resolve().parents[1]
PIPE_COUNTS = [8, 12, 16, 25, 48]
SEEDS = range(10)


@pytest.fixture(autouse=True)
def isolated_run(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(scene_module, "add_overpasses", lambda scene, count, rng: scene)


def params(n_pipes, crossing_rate=0.0):
    return {"n_pipes": n_pipes, "crossing_rate": crossing_rate, "degradation": 0.5}


def sample(n_pipes, seed, crossing_rate=0.0):
    return sample_scene(params(n_pipes, crossing_rate), np.random.default_rng(seed))


def test_scenes_validate_against_schema():
    for n_pipes in PIPE_COUNTS:
        for seed in SEEDS:
            Scene.model_validate(sample(n_pipes, seed))


def test_same_seed_gives_identical_json():
    first = sample(16, 7)
    second = sample(16, 7)
    assert first == second
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def test_does_not_touch_global_numpy_state():
    np.random.seed(123)
    before = np.random.get_state()[1].copy()
    sample(16, 3)
    assert (np.random.get_state()[1] == before).all()


def test_shape_edges_source_and_fixtures():
    for n_pipes in PIPE_COUNTS:
        for seed in SEEDS:
            scene = sample(n_pipes, seed)
            cols, rows = scene["grid"]
            assert cols * rows >= n_pipes + 2
            assert len(scene["edges"]) == n_pipes

            degree = {node: 0 for node in scene["nodes"]}
            for a, b in scene["edges"]:
                degree[a] += 1
                degree[b] += 1
            assert all(degree[node] > 0 for node in scene["nodes"])

            col, row = scene["nodes"][scene["source"]]
            assert col in (0, cols - 1) or row in (0, rows - 1)
            assert degree[scene["source"]] == 1

            fixture_count = len(scene["fixtures"])
            assert fixture_count >= 1
            assert sorted(scene["fixtures"], key=lambda k: int(k[1:])) == [
                f"F{i + 1}" for i in range(fixture_count)
            ]
            assert scene["source"] not in scene["fixtures"].values()


def test_reachable_share_within_band():
    for n_pipes in PIPE_COUNTS:
        for seed in SEEDS:
            scene = sample(n_pipes, seed)
            share = len(real_reachable(scene)) / len(scene["fixtures"])
            assert 0.2 <= share <= 0.8


def test_trivial_scene_is_logged_and_resampled(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    calls = []

    def fake_reachable(scene):
        calls.append(scene)
        return [] if len(calls) == 1 else real_reachable(scene)

    monkeypatch.setattr(scene_module, "reachable", fake_reachable)
    scene = sample(24, 1)

    Scene.model_validate(scene)
    assert len(calls) == 2
    rows = (tmp_path / "reports" / "rejections.jsonl").read_text().splitlines()
    assert len(rows) == 1
    row = json.loads(rows[0])
    assert row["kind"] == "trivial_answer"
    assert row["task_id"] is None
    assert re.fullmatch(r"n_pipes=24 crossing_rate=0\.0 attempt=1 share=0\.00", row["detail"])


def test_attempt_cap_raises(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(scene_module, "reachable", lambda scene: [])

    with pytest.raises(RuntimeError):
        sample(16, 2)

    rows = (tmp_path / "reports" / "rejections.jsonl").read_text().splitlines()
    assert len(rows) == 200


def test_no_overpass_call_without_crossings(monkeypatch):
    calls = []
    monkeypatch.setattr(
        scene_module, "add_overpasses", lambda scene, count, rng: calls.append(count) or scene
    )
    sample(16, 4, crossing_rate=0.0)
    assert calls == []


def test_overpass_count_matches_crossing_rate(monkeypatch):
    calls = []

    def spy(scene, count, rng):
        calls.append(count)
        return scene

    monkeypatch.setattr(scene_module, "add_overpasses", spy)
    sample(24, 5, crossing_rate=0.18)
    assert calls
    assert all(count == round(0.18 * 24) for count in calls)
