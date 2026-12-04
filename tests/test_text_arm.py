import json
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.ablation import text
from pointbreak.config import load_config
from pointbreak.families.pipenet import answer, prompt
from pointbreak.harness.cache import SqliteCache, cache_key
from pointbreak.harness.types import CacheMiss, Completion, Mode, Response

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


@pytest.fixture
def cfg():
    return load_config(CONFIG)


@pytest.fixture
def tasks(load_scene):
    built = []
    for name in ("scene_basic", "scene_overpass"):
        scene = load_scene(name)
        built.append(
            text.Task(
                task_id=name,
                family="pipenet",
                params={},
                seed=0,
                scene=scene,
                question=prompt.FORMAL_QUESTION,
                answer=answer.answer(scene, prompt.FORMAL_QUESTION),
                image=Image.new("RGB", (4, 4), "white"),
            )
        )
    return built


class FakeClient:
    replies: dict[str, str] = {}
    error: Exception | None = None
    calls: list[tuple] = []

    def __init__(self, cfg, backend, cache, mode):
        self.mode = mode

    async def ask(self, alias, task_id, image_png, question, system):
        if self.error is not None:
            raise self.error
        self.calls.append((alias, task_id, image_png, question, system))
        return Response(text=self.replies[task_id], usage={}, cached=True, key=task_id)


@pytest.fixture
def fake(monkeypatch):
    class Fresh(FakeClient):
        replies = {}
        calls = []

    monkeypatch.setattr(text, "make_backend", lambda provider: provider)
    monkeypatch.setattr(text, "SqliteCache", dict)
    monkeypatch.setattr(text, "Client", Fresh)
    return Fresh


def reply(labels: list[str]) -> str:
    return "because\nANSWER: " + (", ".join(labels) or "NONE")


def test_sends_scene_json_with_legend_and_no_image(cfg, tasks, fake):
    fake.replies = {t.task_id: reply(t.answer) for t in tasks}
    text.run_arm(cfg, tasks, "haiku", Mode.replay)
    assert [c[1] for c in fake.calls] == [t.task_id for t in tasks]
    for task, (alias, _, png, question, system) in zip(tasks, fake.calls, strict=True):
        assert alias == "haiku"
        assert png == b""
        assert system == prompt.SYSTEM_PROMPT
        scene = json.dumps(task.scene, sort_keys=True, indent=2)
        assert question == f"Scene (JSON):\n{scene}\n\n{prompt.FORMAL_QUESTION}"
        assert question.endswith(prompt.ANSWER_FORMAT_LINE)


def test_scores_replies_in_task_order(cfg, tasks, fake):
    fake.replies = {tasks[0].task_id: reply(tasks[0].answer), tasks[1].task_id: "no idea"}
    good, bad = text.run_arm(cfg, tasks, "haiku", Mode.replay)
    assert (good.task_id, bad.task_id) == (tasks[0].task_id, tasks[1].task_id)
    assert good.model == "haiku" and good.cached
    assert good.correct and not good.parse_fail and good.jaccard == 1.0
    assert good.parsed == tasks[0].answer
    assert not bad.correct and bad.parse_fail and bad.parsed is None and bad.jaccard == 0.0
    assert bad.response == "no idea"


def test_uses_the_provider_of_the_alias(cfg, tasks, fake, monkeypatch):
    seen = []
    monkeypatch.setattr(text, "make_backend", seen.append)
    fake.replies = {t.task_id: "x" for t in tasks}
    text.run_arm(cfg, tasks, "claude", Mode.replay)
    assert seen == ["anthropic"]


def test_empty_task_list_makes_nothing(cfg, monkeypatch):
    def boom(*args):
        raise AssertionError("must not be built")

    for name in ("make_backend", "SqliteCache", "Client"):
        monkeypatch.setattr(text, name, boom)
    assert text.run_arm(cfg, [], "haiku", Mode.replay) == []


def test_cache_miss_propagates(cfg, tasks, fake):
    fake.error = CacheMiss("haiku")
    with pytest.raises(CacheMiss):
        text.run_arm(cfg, tasks, "haiku", Mode.replay)


def test_cache_key_differs_from_the_vision_arm():
    args = ("model", {"temperature": 0}, "v1")
    assert cache_key(*args, b"", "q") != cache_key(*args, b"\x89PNG", "q")


def test_recorded_replies_replay_through_the_real_client(cfg, tasks, tmp_path, monkeypatch):
    class Backend:
        name = "fake"
        images: list[bytes] = []

        async def complete(self, model, system, question, image_png, settings):
            self.images.append(image_png)
            return Completion(text="ANSWER: NONE", usage={})

    cache = SqliteCache(tmp_path / "responses.db")
    monkeypatch.setattr(text, "SqliteCache", lambda: cache)
    monkeypatch.setattr(text, "make_backend", lambda provider: Backend())
    first = text.run_arm(cfg, tasks, "haiku", Mode.record)
    second = text.run_arm(cfg, tasks, "haiku", Mode.replay)
    assert Backend.images == [b"", b""]
    assert [r.cached for r in first] == [False, False]
    assert [r.cached for r in second] == [True, True]
    assert [r.response for r in second] == [r.response for r in first]
