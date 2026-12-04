import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

import pointbreak.families.pipenet.scene as scene_module
from pointbreak.families.pipenet import render
from pointbreak.families.pipenet.answer import reachable
from pointbreak.families.pipenet.overpass import _blocks_valve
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
DENSE_HASHES = [
    (64, 0.3, 5002, "c6fa82a7d956ed44"),
    (64, 0.6, 5000, "fc7d4d72d9ff18bc"),
    (80, 0.0, 5000, "d7c2c8535bb67106"),
    (80, 0.6, 5000, "14a91ee8e9b8930d"),
]


@pytest.fixture(autouse=True)
def isolated_run(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)


def sample(n_pipes, crossing_rate, seed):
    params = {"n_pipes": n_pipes, "crossing_rate": crossing_rate}
    return scene_module.sample_scene(params, np.random.default_rng(seed))


def digest(scene):
    return hashlib.sha256(json.dumps(scene, sort_keys=True).encode()).hexdigest()[:16]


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


def depends(scene):
    return reachable(scene) != reachable({**scene, "overpasses": []})


def check_valves(scene):
    valves = scene["valves"]
    assert [v["label"] for v in valves] == [f"V{i + 1}" for i in range(len(valves))]
    assert all(v["edge"] in scene["edges"] for v in valves)
    for o in scene["overpasses"]:
        for v in valves:
            edge = [sorted(v["edge"])]
            assert not _blocks_valve(o["from"], o["to"], o["crosses"], edge, scene["nodes"])


@pytest.mark.parametrize("n_pipes,crossing_rate", SETTINGS)
def test_dense_settings_sample(n_pipes, crossing_rate):
    for seed in SEEDS:
        scene = sample(n_pipes, crossing_rate, seed)
        Scene.model_validate(scene)
        render.label_boxes(scene)
        check_valves(scene)
        assert 0.2 <= share(scene) <= 0.8
        assert flips(scene) > 0
        if n_pipes > scene_module.PLAIN_PIPES and scene["overpasses"]:
            assert depends(scene)


@pytest.fixture(scope="module")
def repaired(tmp_path_factory):
    path = tmp_path_factory.mktemp("repair")
    shutil.copy(ROOT / "config.yaml", path)
    rng = np.random.default_rng(5000)
    scenes = {(64, 0.6): [], (64, 0.3): [], (80, 0.0): []}
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(path)
        for setting, found in scenes.items():
            while len(found) < 6:
                scene = scene_module._sample_once(*setting, rng)
                if scene is None or not scene_module._fits({**scene, "valves": []}):
                    continue
                scene = scene_module._close_valves(scene, rng)
                if scene is not None and scene_module._fits(scene):
                    found.append(scene)
    return scenes


def test_repair_keeps_scene_consistent(repaired):
    for scene in sum(repaired.values(), []):
        Scene.model_validate(scene)
        check_valves(scene)
        assert depends(scene) or not scene["overpasses"]
        closed = sum(v["closed"] for v in scene["valves"]) / len(scene["valves"])
        assert scene["style"]["closed_share"] == closed
        assert 0.2 <= closed <= 0.4


def test_closed_valve_changes_answer_or_carries_overpass(repaired):
    for scene in sum(repaired.values(), []):
        base = reachable(scene)
        for valve in scene["valves"]:
            if valve["closed"]:
                valve["closed"] = False
                assert reachable(scene) != base or not depends(scene)
                valve["closed"] = True


def test_repaired_shares_spread_below_guard(repaired):
    assert all(0.2 <= share(scene) <= 0.8 for scene in sum(repaired.values(), []))
    assert np.median([share(scene) for scene in repaired[(80, 0.0)]]) < 0.45


def test_closed_valves_hide_fixtures_behind_internal_pipes(repaired):
    scenes = sum(repaired.values(), [])
    closed = [(v["edge"], s) for s in scenes for v in s["valves"] if v["closed"]]
    leaf = sum(any(n in s["fixtures"].values() for n in edge) for edge, s in closed)
    assert leaf <= 0.4 * len(closed)
    local = 0
    for scene in scenes:
        touched = {n for v in scene["valves"] if v["closed"] for n in v["edge"]}
        guess = sorted(k for k, n in scene["fixtures"].items() if n not in touched)
        local += guess == reachable(scene)
    assert local <= len(scenes) // 4


def test_closed_valves_are_not_a_label_prefix(repaired):
    spots = [
        i / (len(scene["valves"]) - 1)
        for scene in sum(repaired.values(), [])
        for i, valve in enumerate(scene["valves"])
        if valve["closed"]
    ]
    assert 0.25 <= np.mean(spots) <= 0.75


def test_same_seed_gives_same_dense_scene():
    assert sample(64, 0.6, 5000) == sample(64, 0.6, 5000)


@pytest.mark.parametrize("n_pipes,crossing_rate,seed,pinned", MAIN_HASHES)
def test_default_range_matches_plain_sampler(monkeypatch, n_pipes, crossing_rate, seed, pinned):
    def never(scene, rng):
        raise AssertionError("repair used inside the default range")

    monkeypatch.setattr(scene_module, "_close_valves", never)
    assert digest(sample(n_pipes, crossing_rate, seed)) == pinned


@pytest.mark.parametrize("n_pipes,crossing_rate,seed,pinned", DENSE_HASHES)
def test_dense_scene_matches_pinned_digest(n_pipes, crossing_rate, seed, pinned):
    assert digest(sample(n_pipes, crossing_rate, seed)) == pinned
