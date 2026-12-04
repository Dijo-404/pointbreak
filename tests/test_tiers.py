import copy
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scipy.stats import qmc

from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.emit.tiers import classify, select
from pointbreak.families.pipenet import answer as pipe_answer
from pointbreak.search.fit import predict

ROOT = Path(__file__).resolve().parent.parent


class FakeFamily:
    name = "pipenet"
    system_prompt = ""

    def __init__(self, params, scene, validate_errors=0):
        self.params = params
        self.scene = scene
        self.errors_left = validate_errors

    def sample_scene(self, params, rng):
        return copy.deepcopy(self.scene)

    def make_question(self, scene, rng):
        return "which fixtures receive water?"

    def answer(self, scene, question):
        return pipe_answer.answer(scene, question)

    def render(self, scene, params, rng):
        return Image.new("RGB", (8, 8))

    def validate(self, task):
        if self.errors_left:
            self.errors_left -= 1
            return ["illegible: forced for test"]
        return []


@pytest.fixture
def cfg():
    cfg = load_config(ROOT / "config.yaml")
    cfg.emit.per_tier = 3
    cfg.emit.reference = "haiku"
    cfg.params["n_pipes"] = replace(cfg.params["n_pipes"], high=48)
    return cfg


@pytest.fixture
def sloped():
    return {
        "haiku": np.array([-4.0, 8.0, 0.0, 0.0]),
        "luna": np.array([0.0, 0.0, 0.0, 0.0]),
    }


@pytest.fixture
def in_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    ("p_hat", "tier"),
    [
        (0.80, "easy"),
        (0.79, None),
        (0.65, "frontier"),
        (0.66, None),
        (0.35, "frontier"),
        (0.34, None),
        (0.20, "beyond"),
        (0.21, None),
        (0.95, "easy"),
        (0.05, "beyond"),
    ],
)
def test_classify_boundaries(cfg, p_hat, tier):
    assert classify(p_hat, cfg) == tier


def test_select_fills_each_tier(cfg, sloped, load_scene, in_tmp):
    family = FakeFamily(cfg.params, load_scene("scene_basic"))
    entries = select(cfg, family, sloped)
    tiers = [e.tier for e in entries]
    assert tiers.count("easy") == 3
    assert tiers.count("frontier") == 3
    assert tiers.count("beyond") == 3
    assert all(e.flip is not None for e in entries if e.tier == "frontier")


def test_select_is_repeatable(cfg, sloped, load_scene, in_tmp):
    family = FakeFamily(cfg.params, load_scene("scene_basic"))

    def snapshot():
        return [
            (e.index, e.tier, e.x, e.p_hat, e.task.task_id, e.flip)
            for e in select(cfg, family, sloped)
        ]

    assert snapshot() == snapshot()


def test_index_maps_to_sobol_candidate(cfg, sloped, load_scene, in_tmp):
    family = FakeFamily(cfg.params, load_scene("scene_basic"))
    entries = select(cfg, family, sloped)
    indices = [e.index for e in entries]
    assert len(set(indices)) == len(indices)
    assert min(indices) >= 3000 and max(indices) <= 3999
    points = qmc.Sobol(d=3, scramble=True, seed=cfg.global_seed).random(cfg.search.candidates)
    for e in entries:
        assert e.x == tuple(float(v) for v in points[e.index - 3000])


def test_rejected_candidate_is_logged_and_skipped(cfg, sloped, load_scene, in_tmp):
    family = FakeFamily(cfg.params, load_scene("scene_basic"), validate_errors=1)
    entries = select(cfg, family, sloped)
    points = qmc.Sobol(d=3, scramble=True, seed=cfg.global_seed).random(cfg.search.candidates)
    xs = [tuple(float(v) for v in p) for p in points]
    first = next(
        k
        for k, x in enumerate(xs)
        if classify(float(predict(sloped["haiku"], np.atleast_2d(x))[0]), cfg) is not None
    )
    rejected = 3000 + first
    assert rejected not in {e.index for e in entries}
    lines = [json.loads(x) for x in (in_tmp / "reports/rejections.jsonl").read_text().splitlines()]
    assert [line["kind"] for line in lines] == ["validate"]
    expected = build_task(family, xs[first], rejected, cfg.global_seed)
    assert lines[0]["task_id"] == expected.task_id


def test_short_tiers_raise_after_1000_candidates(cfg, sloped, load_scene, in_tmp):
    scene = load_scene("scene_basic")
    scene["valves"] = []
    family = FakeFamily(cfg.params, scene)
    with pytest.raises(RuntimeError, match="frontier"):
        select(cfg, family, sloped)
    lines = (in_tmp / "reports/rejections.jsonl").read_text().splitlines()
    assert {json.loads(x)["kind"] for x in lines} == {"twin_invalid"}
