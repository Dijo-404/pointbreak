import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

import pointbreak.families.pipenet.scene as scene_module
from pointbreak.families.pipenet import render
from pointbreak.families.pipenet.answer import reachable
from pointbreak.families.pipenet.schema import Scene

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = [(80, 0.6), (64, 0.6), (64, 0.3), (48, 0.6), (80, 0.0)]
SEEDS = range(5000, 5003)
MAIN_HASHES = [
    (42, 0.38394789942909274, 0, "2574e95a08cd5fad"),
    (15, 0.2803610406860911, 1, "e16b5a329fd85074"),
    (45, 0.39167088161107916, 5, "db74bbb88feef531"),
    (48, 0.3, 1000, "04c2ba05aa052f14"),
]


@pytest.fixture(autouse=True)
def isolated_run(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)


def sample(n_pipes, crossing_rate, seed):
    params = {"n_pipes": n_pipes, "crossing_rate": crossing_rate}
    return scene_module.sample_scene(params, np.random.default_rng(seed))


def share(scene):
    return len(reachable(scene)) / len(scene["fixtures"])


def flips(scene):
    base = reachable(scene)
    count = 0
    for valve in scene["valves"]:
        valve["closed"] = not valve["closed"]
        count += reachable(scene) != base
        valve["closed"] = not valve["closed"]
    return count


def check_valves(scene):
    valves = scene["valves"]
    crossed = [edge for o in scene["overpasses"] for edge in o["crosses"]]
    assert [v["label"] for v in valves] == [f"V{i + 1}" for i in range(len(valves))]
    assert all(v["edge"] in scene["edges"] and v["edge"] not in crossed for v in valves)


@pytest.mark.parametrize("n_pipes,crossing_rate", SETTINGS)
def test_dense_settings_sample(n_pipes, crossing_rate):
    for seed in SEEDS:
        scene = sample(n_pipes, crossing_rate, seed)
        Scene.model_validate(scene)
        render.label_boxes(scene)
        check_valves(scene)
        assert 0.2 <= share(scene) <= 0.8
        assert flips(scene) > 0


@pytest.mark.parametrize("n_pipes,crossing_rate", [(80, 0.6), (64, 0.3)])
def test_repair_keeps_scene_consistent(n_pipes, crossing_rate):
    rng = np.random.default_rng(5000)
    repaired = []
    while len(repaired) < 2:
        scene = scene_module._close_bridges(
            scene_module._sample_once(n_pipes, crossing_rate, rng), rng
        )
        if scene is not None:
            repaired.append(scene)
    for scene in repaired:
        Scene.model_validate(scene)
        render.label_boxes(scene)
        check_valves(scene)
        closed = sum(v["closed"] for v in scene["valves"]) / len(scene["valves"])
        assert scene["style"]["closed_share"] == closed


def test_same_seed_gives_same_dense_scene():
    assert sample(64, 0.6, 5000) == sample(64, 0.6, 5000)


@pytest.mark.parametrize("n_pipes,crossing_rate,seed,digest", MAIN_HASHES)
def test_default_range_matches_plain_sampler(monkeypatch, n_pipes, crossing_rate, seed, digest):
    def never(scene, rng):
        raise AssertionError("repair used inside the default range")

    monkeypatch.setattr(scene_module, "_close_bridges", never)
    scene = sample(n_pipes, crossing_rate, seed)
    assert hashlib.sha256(json.dumps(scene, sort_keys=True).encode()).hexdigest()[:16] == digest
