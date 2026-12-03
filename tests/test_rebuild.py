import itertools
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak import families
from pointbreak.checks.rebuild import rebuild_check, rebuild_points
from pointbreak.config import load_config
from pointbreak.families.base import ParamSpec
from pointbreak.search import acquire

ROOT = Path(__file__).parents[1]
POINTS = np.array([[0.1], [0.5], [0.9]])


class FakeFamily:
    name = "fake"
    params = {"x": ParamSpec(0.0, 1.0, "float")}
    system_prompt = ""

    def __init__(self, render_source=None):
        self.render_source = render_source

    def sample_scene(self, params, rng):
        return {"v": int(rng.integers(0, 256))}

    def make_question(self, scene, rng):
        return "q"

    def answer(self, scene, question):
        return ["A", "B"]

    def render(self, scene, params, rng):
        value = int(rng.integers(0, 256))
        if self.render_source is not None:
            value = next(self.render_source)
        return Image.new("RGB", (8, 8), (value, value, value))

    def validate(self, task):
        return []


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


@pytest.fixture
def fake_points(monkeypatch):
    monkeypatch.setattr(acquire, "initial_points", lambda n, seed: POINTS[:n])


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_rebuild_check_passes_for_deterministic_family(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    result = rebuild_check(cfg, 3)
    assert result["ok"] is True
    assert result["n"] == 3
    assert [t["match"] for t in result["tasks"]] == [True, True, True]
    assert all(len(t["image_sha256"]) == 64 for t in result["tasks"])


def test_rebuild_check_writes_report(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(families, "load_family", lambda cfg: FakeFamily())
    returned = rebuild_check(cfg, 2)
    text = (in_tmp / "reports" / "rebuild_check.json").read_text()
    assert json.loads(text) == returned
    assert text == json.dumps(returned, indent=2, sort_keys=True) + "\n"


def test_rebuild_check_fails_when_builds_differ(cfg, fake_points, in_tmp, monkeypatch):
    monkeypatch.setattr(
        families, "load_family", lambda cfg: FakeFamily(render_source=itertools.count())
    )
    result = rebuild_check(cfg, 2)
    assert result["ok"] is False
    assert [t["match"] for t in result["tasks"]] == [False, False]
    assert json.loads((in_tmp / "reports" / "rebuild_check.json").read_text())["ok"] is False


def test_rebuild_points_use_index_range_and_seed(cfg, monkeypatch):
    seen = []

    def fake_points(n, seed):
        seen.append((n, seed))
        return POINTS[:n]

    monkeypatch.setattr(acquire, "initial_points", fake_points)
    points = rebuild_points(cfg, 3)
    assert seen == [(3, cfg.global_seed)]
    assert [index for index, _ in points] == [5000, 5001, 5002]
