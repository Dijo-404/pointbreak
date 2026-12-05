import json
from pathlib import Path

import pytest
from PIL import Image

from pointbreak.ablation import code
from pointbreak.config import load_config
from pointbreak.families.pipenet import prompt
from pointbreak.harness.types import CacheMiss, Mode, Response

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
REPLY = "here\n```python\nprint('ANSWER: F1')\n```\n"


class MemoryCache(dict):
    def put(self, key, model, task_id, response, usage):
        self[key] = Response(text=response, usage=usage, cached=True, key=key)
        self.models = getattr(self, "models", []) + [(model, task_id)]


@pytest.fixture
def cfg():
    return load_config(CONFIG)


@pytest.fixture
def task(load_scene):
    return code.Task(
        task_id="t1",
        family="pipenet",
        params={},
        seed=0,
        scene=load_scene("scene_basic"),
        question=prompt.FORMAL_QUESTION,
        answer=["F1"],
        image=Image.new("RGB", (4, 4), "white"),
    )


@pytest.fixture
def fake(monkeypatch):
    class Fake:
        asked: list[tuple] = []
        runs: list[tuple] = []
        cache = MemoryCache()

    class Client:
        def __init__(self, cfg, backend, cache, mode):
            pass

        async def ask(self, alias, task_id, image_png, question, system):
            Fake.asked.append((alias, task_id, image_png, question, system))
            return Response(text=REPLY, usage={}, cached=False, key="k")

    def run_code(source, scene, timeout_s, memory_mb):
        Fake.runs.append((source, timeout_s, memory_mb))
        return "ANSWER: F1\n"

    monkeypatch.setattr(code, "make_backend", lambda provider: provider)
    monkeypatch.setattr(code, "Client", Client)
    monkeypatch.setattr(code, "SqliteCache", lambda: Fake.cache)
    monkeypatch.setattr(code, "run_code", run_code)
    return Fake


@pytest.mark.parametrize(
    ("reply", "source"),
    [
        ("a\n```python\nx = 1\n```\nb\n```python\ny\n```", "x = 1\n"),
        ("```\nx = 1\n```", "x = 1\n"),
        ("```json\n{}\n```\n\n```python\nx = 1\n```", "x = 1\n"),
        ("x = 1", "x = 1"),
        ("```py\nx = 1\n```", "x = 1\n"),
        ("```Python3\nx = 1\n```", "x = 1\n"),
        ("```PYTHON\nx = 1\n```", "x = 1\n"),
        ("cut off\n```python\nx = 1\ny = (", "x = 1\ny = ("),
    ],
)
def test_extracts_code(reply, source):
    assert code.extract_code(reply) == source


def test_runs_the_models_code_and_scores_the_output(cfg, task, fake):
    (result,) = code.run_arm(cfg, [task], Mode.record)
    alias, task_id, png, question, system = fake.asked[0]
    assert (alias, task_id, png, system) == ("codex", "t1", b"", prompt.SYSTEM_PROMPT)
    assert "/work/scene.json" in question and "```python" in question
    assert "`ANSWER: F2, F5` or `ANSWER: NONE`" in question
    assert prompt.ANSWER_FORMAT_LINE not in question and "reasoning" not in question
    assert json.dumps(task.scene, sort_keys=True, indent=2) in question
    assert fake.runs == [("print('ANSWER: F1')\n", 10, 512)]
    assert result.correct and result.parsed == ["F1"] and result.jaccard == 1.0
    assert result.model == "codex" and result.response == REPLY
    assert fake.cache.models == [("sandbox", "t1")]


@pytest.mark.parametrize("second", [Mode.record, Mode.live, Mode.replay])
def test_second_run_uses_the_sandbox_cache(cfg, task, fake, second):
    first = code.run_arm(cfg, [task], Mode.record)
    assert code.run_arm(cfg, [task], second)[0].parsed == first[0].parsed
    assert len(fake.runs) == 1


def test_replay_miss_raises(cfg, task, fake):
    with pytest.raises(CacheMiss):
        code.run_arm(cfg, [task], Mode.replay)
    assert fake.runs == []


def test_code_model_must_have_code_role(cfg, task, fake):
    cfg.ablation.code_model = "haiku"
    with pytest.raises(ValueError, match="code role"):
        code.run_arm(cfg, [task], Mode.replay)
