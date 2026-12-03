import json
import shutil
from pathlib import Path

import pytest

from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.families.pipenet.answer import answer
from pointbreak.families.pipenet.schema import Scene
from pointbreak.io import png_bytes
from pointbreak.search.acquire import initial_points

ROOT = Path(__file__).resolve().parents[1]
POINTS = [tuple(x) for x in initial_points(16, seed=11).tolist()] + [(0.0,) * 3, (1.0,) * 3]
INDICES = range(4)


@pytest.fixture
def setup(monkeypatch, tmp_path):
    shutil.copy(ROOT / "config.yaml", tmp_path)
    monkeypatch.chdir(tmp_path)
    cfg = load_config()
    return load_family(cfg), cfg.global_seed


def test_valve_beside_overpass_end_builds(setup):
    family, seed = setup
    task = build_task(family, (0.5, 0.3, 0.8), 0, seed)
    assert any(v["label"] == "V6" for v in task.scene["valves"])
    assert task.scene["overpasses"]


def test_built_tasks_are_sound_and_reproducible(setup):
    family, seed = setup
    sizes = {}
    for x in POINTS:
        for index in INDICES:
            task = build_task(family, x, index, seed)
            again = build_task(family, x, index, seed)
            Scene.model_validate(task.scene)
            assert task.answer == answer(task.scene, task.question)
            grid = tuple(task.scene["grid"])
            assert sizes.setdefault(grid, task.image.size) == task.image.size
            assert max(task.image.size) == 1024
            assert png_bytes(task.image) == png_bytes(again.image)
            assert json.dumps(task.scene, sort_keys=True) == json.dumps(again.scene, sort_keys=True)
