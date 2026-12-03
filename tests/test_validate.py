import shutil
from types import SimpleNamespace

import pytesseract
import pytest
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from pointbreak.families.base import Task
from pointbreak.families.pipenet import answer, render, validate
from pointbreak.families.pipenet.prompt import FORMAL_QUESTION

REAL_ILLEGIBLE = validate._illegible_labels
TESSERACT = shutil.which("tesseract") is not None


@pytest.fixture(autouse=True)
def rejected(monkeypatch):
    log = []
    monkeypatch.setattr(validate, "_illegible_labels", lambda scene, seed: [])
    monkeypatch.setattr(
        validate, "log_rejection", lambda kind, task_id, detail, **_: log.append(kind)
    )
    return log


def make_task(scene, stored=None, seed=7):
    recomputed = answer.answer(scene, FORMAL_QUESTION)
    return Task(
        task_id="task-1",
        family="pipenet",
        params={},
        seed=seed,
        scene=scene,
        question=FORMAL_QUESTION,
        answer=recomputed if stored is None else stored,
        image=Image.new("RGB", (8, 8)),
    )


def kinds(problems):
    return [problem.split(": ", 1)[0] for problem in problems]


def test_consistent_task_has_no_problems(load_scene, rejected):
    assert validate.validate(make_task(load_scene("scene_basic"))) == []
    assert rejected == []


def test_overpass_task_has_no_problems(load_scene):
    assert validate.validate(make_task(load_scene("scene_overpass"))) == []


def test_tampered_answer_gives_answer_kind(load_scene):
    problems = validate.validate(make_task(load_scene("scene_basic"), stored=["F1"]))
    assert kinds(problems) == ["answer"]


def test_broken_nodes_give_only_schema_kind(load_scene):
    scene = load_scene("scene_basic")
    task = make_task(scene)
    del scene["nodes"]
    assert kinds(validate.validate(task)) == ["schema"]


def test_removing_valves_gives_trivial_answer(load_scene):
    scene = load_scene("scene_basic")
    scene["valves"] = []
    assert kinds(validate.validate(make_task(scene))) == ["trivial_answer"]


def test_logged_kinds_match_returned_kinds(load_scene, rejected):
    scene = load_scene("scene_basic")
    scene["valves"] = []
    problems = validate.validate(make_task(scene, stored=["F9"]))
    assert kinds(problems) == ["answer", "trivial_answer"]
    assert rejected == kinds(problems)


def test_reach_bounds_are_inclusive(load_scene, monkeypatch):
    scene = load_scene("scene_basic")
    share = len(answer.answer(scene, FORMAL_QUESTION)) / len(scene["fixtures"])
    bounds = SimpleNamespace(validators=SimpleNamespace(reach_min=share, reach_max=share))
    monkeypatch.setattr(validate, "load_config", lambda: bounds)
    assert validate.validate(make_task(scene)) == []


def test_missing_config_uses_default_bounds(load_scene, monkeypatch):
    def missing():
        raise OSError("no config.yaml")

    monkeypatch.setattr(validate, "load_config", missing)
    assert (validate.REACH_MIN, validate.REACH_MAX) == (0.2, 0.8)
    scene = load_scene("scene_basic")
    assert validate.validate(make_task(scene)) == []
    monkeypatch.setattr(validate, "REACH_MAX", 0.6)
    assert kinds(validate.validate(make_task(scene))) == ["trivial_answer"]
    monkeypatch.setattr(validate, "REACH_MAX", 0.8)
    scene["valves"] = []
    assert kinds(validate.validate(make_task(scene))) == ["trivial_answer"]


def test_missing_tesseract_warns_and_skips(load_scene, monkeypatch, rejected):
    calls = []
    monkeypatch.setattr(shutil, "which", lambda name: None)
    monkeypatch.setattr(validate, "_illegible_labels", lambda scene, seed: calls.append(seed))
    with pytest.warns(UserWarning, match="tesseract"):
        problems = validate.validate(make_task(load_scene("scene_basic")))
    assert problems == []
    assert calls == []
    assert rejected == []


@pytest.mark.skipif(not TESSERACT, reason="tesseract binary not installed")
def test_blank_render_reports_every_label(load_scene, monkeypatch, rejected):
    scene = load_scene("scene_basic")
    monkeypatch.setattr(validate, "_illegible_labels", REAL_ILLEGIBLE)
    monkeypatch.setattr(
        render, "draw_clean", lambda scene, rng: Image.new("L", (400, 400), 255)
    )
    problems = validate.validate(make_task(scene))
    expected = [*scene["fixtures"], *(v["label"] for v in scene["valves"])]
    assert kinds(problems) == ["illegible"] * len(expected)
    assert rejected == ["illegible"] * len(expected)


@pytest.mark.skipif(not TESSERACT, reason="tesseract binary not installed")
def test_drawn_labels_pass_legibility(load_scene, monkeypatch):
    scene = load_scene("scene_basic")
    font = ImageFont.truetype(font_manager.findfont("DejaVu Sans"), 40)

    def draw_labels(scene, rng):
        image = Image.new("L", (800, 600), 255)
        draw = ImageDraw.Draw(image)
        labels = [*scene["fixtures"], *(v["label"] for v in scene["valves"])]
        for i, label in enumerate(labels):
            draw.text((80 + 360 * (i % 2), 60 + 180 * (i // 2)), label, fill=0, font=font)
        return image

    monkeypatch.setattr(validate, "_illegible_labels", REAL_ILLEGIBLE)
    monkeypatch.setattr(render, "draw_clean", draw_labels)
    problems = validate.validate(make_task(scene))
    image = draw_labels(scene, None)
    assert problems == [], pytesseract.image_to_string(image, config="--psm 11")
