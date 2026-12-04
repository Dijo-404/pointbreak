import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from pointbreak import io
from pointbreak.build import build_task
from pointbreak.config import load_config
from pointbreak.families import load_family
from pointbreak.families.pipenet import prompt
from pointbreak.harness.types import CacheMiss, Completion, Mode, Response
from pointbreak.phrasing import run as mod
from pointbreak.phrasing.names import NAMES, assign_names
from pointbreak.phrasing.templates import Template

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
TEMPLATES = [Template("a", "first"), Template("b", "second")]
X = (0.0, 0.0, 0.0)


def test_names_are_twelve_unique_and_short_enough_to_render():
    assert len(NAMES) == 12 == len(set(NAMES)) == load_config(CONFIG).phrasing.names
    assert max(map(len, NAMES)) <= 24


def test_assign_names_is_seeded_and_never_repeats():
    labels = [f"F{i}" for i in range(1, 8)]
    first = assign_names(labels, np.random.default_rng(3))
    assert first == assign_names(labels, np.random.default_rng(3))
    assert list(first) == labels
    assert len(set(first.values())) == 7 and set(first.values()) <= set(NAMES)
    assert first != assign_names(labels, np.random.default_rng(4))


def test_fixtures_beyond_twelve_keep_the_bare_label():
    labels = [f"F{i}" for i in range(1, 16)]
    names = assign_names(labels, np.random.default_rng(0))
    assert list(names) == labels[:12]
    assert sorted(names.values()) == sorted(NAMES)


def make_benchmark(cfg, root: Path):
    family = load_family(cfg)
    main = build_task(family, X, 3000, cfg.global_seed)
    flip = main.scene["valves"][0]["label"]
    twin = build_task(family, X, 3000, cfg.global_seed, flip=flip)
    folder = root / "frontier" / main.task_id
    io.save_task(main, folder, x=list(X), index=3000, tier="frontier")
    io.save_task(
        twin,
        folder / "twin",
        x=list(X),
        index=3000,
        tier="frontier",
        twin_of=main.task_id,
        flip=flip,
    )
    (root / "manifest.json").write_text(json.dumps({"files": {}}))
    return main, twin, flip


@pytest.fixture
def setup(tmp_path, monkeypatch):
    cfg = load_config(CONFIG)
    cfg.phrasing.tasks = 2
    shutil.copy(CONFIG, tmp_path)
    monkeypatch.chdir(tmp_path)
    main, twin, flip = make_benchmark(cfg, tmp_path / "benchmark" / "v1")
    seen = {"asked": [], "built": []}
    real_build = build_task

    def fake_build(family, x, index, global_seed, flip=None, name_fixtures=None):
        # The renderer cannot always place long names (issue 74), so names are checked, not drawn.
        task = real_build(family, x, index, global_seed, flip=flip)
        task.scene["names"] = name_fixtures(task.scene)
        task.image = Image.new("RGB", (8, 8))
        seen["built"].append((x, index, flip, task.scene["names"]))
        return task

    class FakeClient:
        error = None

        def __init__(self, cfg, backend, cache, mode):
            pass

        async def ask(self, alias, task_id, image_png, question, system):
            if self.error:
                raise self.error
            seen["asked"].append((alias, task_id, image_png, question, system))
            answer = next(t.answer for t in (main, twin) if t.task_id == task_id)
            formal = question == prompt.FORMAL_QUESTION
            right = formal or alias == "luna"
            text = "ANSWER: " + (", ".join(answer) or "NONE") if right else "dunno"
            return Response(text=text, usage={}, cached=True, key="k")

    monkeypatch.setattr(mod, "build_task", fake_build)
    monkeypatch.setattr(mod, "load_templates", lambda: TEMPLATES)
    monkeypatch.setattr(mod, "fill", lambda t, scene, rng: f"{t.text} {prompt.ANSWER_FORMAT_LINE}")
    monkeypatch.setattr(mod, "Client", FakeClient)
    monkeypatch.setattr(mod, "make_backend", lambda provider: provider)
    monkeypatch.setattr(mod, "SqliteCache", dict)
    return cfg, main, twin, flip, seen, FakeClient


def test_asks_each_vision_model_both_wordings_on_the_same_image(setup):
    cfg, main, twin, flip, seen, _ = setup
    mod.run_phrasing(cfg, "main", Mode.replay)
    assert sorted({c[0] for c in seen["asked"]}) == cfg.vision_models()
    assert len(seen["asked"]) == 2 * 2 * 2
    for alias in cfg.vision_models():
        for task in (main, twin):
            calls = [c for c in seen["asked"] if c[:2] == (alias, task.task_id)]
            questions = [c[3] for c in calls]
            assert prompt.FORMAL_QUESTION in questions and len(set(questions)) == 2
            assert all(q.endswith(prompt.ANSWER_FORMAT_LINE) for q in questions)
            assert len({c[2] for c in calls}) == 1
            assert all(c[4] == prompt.SYSTEM_PROMPT for c in calls)


def test_rebuilds_from_the_task_record_with_seeded_names(setup):
    cfg, main, twin, flip, seen, _ = setup
    mod.run_phrasing(cfg, "main", Mode.replay)
    assert [b[:3] for b in seen["built"]] == [(X, 3000, None), (X, 3000, flip)]
    expected = assign_names(sorted(main.scene["fixtures"]), np.random.default_rng(main.seed))
    assert [b[3] for b in seen["built"]] == [expected, expected]


def test_writes_the_report_shape(setup):
    cfg, *_ = setup
    result = mod.run_phrasing(cfg, "main", Mode.replay)
    text = Path("reports/phrasing.json").read_text()
    assert text == json.dumps(result, indent=2, sort_keys=True) + "\n"
    assert set(result) == set(cfg.vision_models())
    haiku = result["haiku"]
    assert set(haiku) == {"formal", "casual", "gap", "ci95", "p_value", "per_template"}
    assert (haiku["formal"], haiku["casual"], haiku["gap"]) == (1.0, 0.0, 1.0)
    assert result["luna"]["gap"] == 0.0
    assert set(haiku["per_template"]) <= {"a", "b"}
    assert sum(t["n"] for t in haiku["per_template"].values()) == 2
    assert all(t["exploratory"] is True for t in haiku["per_template"].values())
    mod.run_phrasing(cfg, "main", Mode.replay)
    assert Path("reports/phrasing.json").read_text() == text


def test_a_record_that_does_not_rebuild_raises(setup):
    cfg, *_, seen, _ = setup
    cfg.global_seed += 1
    with pytest.raises(ValueError, match="rebuild"):
        mod.run_phrasing(cfg, "main", Mode.replay)
    assert seen["asked"] == []


def test_cache_miss_propagates_and_writes_nothing(setup):
    cfg, *_, client = setup
    client.error = CacheMiss("haiku")
    with pytest.raises(CacheMiss):
        mod.run_phrasing(cfg, "main", Mode.replay)
    assert not Path("reports/phrasing.json").exists()


def test_end_to_end_with_the_real_generator_and_client(tmp_path, monkeypatch):
    cfg = load_config(CONFIG)
    cfg.phrasing.tasks = 2
    shutil.copy(CONFIG, tmp_path)
    monkeypatch.chdir(tmp_path)
    make_benchmark(cfg, tmp_path / "benchmark" / "v1")
    images = []

    class Backend:
        name = "fake"

        async def complete(self, model, system, question, image_png, settings):
            images.append(image_png)
            return Completion(text="ANSWER: NONE", usage={})

    monkeypatch.setattr(mod, "make_backend", lambda provider: Backend())
    monkeypatch.setattr(mod, "load_templates", lambda: TEMPLATES)
    monkeypatch.setattr(
        mod,
        "fill",
        lambda t, scene, rng: f"{t.text} {sorted(scene['names'].values())[0]}",
    )
    recorded = mod.run_phrasing(cfg, "main", Mode.record)
    assert len(images) == 8 and len(set(images)) == 2
    assert mod.run_phrasing(cfg, "main", Mode.replay) == recorded
    assert len(images) == 8
