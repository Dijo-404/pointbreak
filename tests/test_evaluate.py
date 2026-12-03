import asyncio
import io
from pathlib import Path

from PIL import Image

from pointbreak.config import load_config
from pointbreak.families.base import Task
from pointbreak.harness import evaluate as ev
from pointbreak.harness.image import blank_like, prepare
from pointbreak.harness.types import Mode, Response

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config(ROOT / "config.yaml")
LONG = CFG.settings.image_long_side


def make_task(task_id: str, answer: list[str], color=(200, 30, 30)) -> Task:
    return Task(
        task_id=task_id,
        family="pipenet",
        params={},
        seed=1,
        scene={},
        question="Which pipes fail?",
        answer=answer,
        image=Image.new("RGB", (300, 150), color),
    )


class FakeClient:
    def __init__(self, replies: dict[str, str], delays: dict[str, float] | None = None):
        self.replies = replies
        self.delays = delays or {}
        self.calls = []
        self.done = []

    async def ask(self, alias, task_id, image_png, question, system):
        self.calls.append((alias, task_id, image_png, question, system))
        await asyncio.sleep(self.delays.get(task_id, 0))
        self.done.append(task_id)
        return Response(text=self.replies[task_id], usage={}, cached=False, key=task_id)


def run(tasks, replies, blind=False, delays=None):
    client = FakeClient(replies, delays)
    results = asyncio.run(ev.evaluate_tasks(client, CFG, "haiku", tasks, "SYS", blind))
    return results, client


def test_results_keep_input_order_and_score_answers():
    tasks = [make_task("t1", ["F1", "F2"]), make_task("t2", ["F3"]), make_task("t3", [])]
    replies = {"t1": "reasoning\nANSWER: F2, F1", "t2": "ANSWER: F1", "t3": "ANSWER: NONE"}
    delays = {"t1": 0.03, "t2": 0.02, "t3": 0.01}
    results, client = run(tasks, replies, delays=delays)
    assert client.done == ["t3", "t2", "t1"]
    assert [r.task_id for r in results] == ["t1", "t2", "t3"]
    assert results[0].correct and results[0].jaccard == 1.0
    assert results[0].parsed == ["F1", "F2"]
    assert results[1].correct is False
    assert results[1].jaccard == 0.0
    assert results[2].correct and results[2].parsed == []
    assert all(r.model == "haiku" and r.cached is False for r in results)
    assert results[1].response == "ANSWER: F1"


def test_missing_answer_line_is_parse_fail():
    results, _ = run([make_task("t1", ["F1"])], {"t1": "I think F1 is broken."})
    r = results[0]
    assert r.parse_fail is True
    assert r.parsed is None
    assert r.correct is False
    assert r.jaccard == 0.0


def test_blind_sends_blank_image_never_original():
    task = make_task("t1", ["F1"])
    results, client = run([task], {"t1": "ANSWER: F1"}, blind=True)
    sent = client.calls[0][2]
    assert sent == prepare(blank_like(task.image), LONG)
    assert sent != prepare(task.image, LONG)
    assert results[0].correct is True


def test_non_blind_sends_prepared_original_and_passes_arguments():
    task = make_task("t1", ["F1"])
    _, client = run([task], {"t1": "ANSWER: F1"})
    alias, task_id, png, question, system = client.calls[0]
    assert (alias, task_id, question, system) == ("haiku", "t1", "Which pipes fail?", "SYS")
    assert png == prepare(task.image, LONG)
    assert Image.open(io.BytesIO(png)).size == (LONG, LONG // 2)


def test_make_evaluator_runs_tasks_offline(monkeypatch, tmp_path):
    created = {}

    class RecordingClient(FakeClient):
        def __init__(self, cfg, backend, cache, mode):
            super().__init__({"t1": "ANSWER: F1", "t2": "no answer"})
            created.update(backend=backend, cache=cache, mode=mode)

    monkeypatch.setattr(ev, "make_backend", lambda provider: f"backend:{provider}")
    monkeypatch.setattr(ev, "Client", RecordingClient)
    monkeypatch.setattr(ev, "SqliteCache", lambda: f"cache:{tmp_path}")

    evaluator = ev.make_evaluator(CFG, "haiku", Mode.replay)
    results = evaluator([make_task("t1", ["F1"]), make_task("t2", ["F1"])])
    assert [r.task_id for r in results] == ["t1", "t2"]
    assert results[0].correct is True
    assert results[1].parse_fail is True
    assert created == {
        "backend": "backend:openrouter",
        "cache": f"cache:{tmp_path}",
        "mode": Mode.replay,
    }


def test_make_evaluator_blind_uses_blank_images(monkeypatch):
    sent = []

    class RecordingClient(FakeClient):
        def __init__(self, cfg, backend, cache, mode):
            super().__init__({"t1": "ANSWER: NONE"})

        async def ask(self, alias, task_id, image_png, question, system):
            sent.append(image_png)
            return await super().ask(alias, task_id, image_png, question, system)

    monkeypatch.setattr(ev, "make_backend", lambda provider: None)
    monkeypatch.setattr(ev, "Client", RecordingClient)
    monkeypatch.setattr(ev, "SqliteCache", lambda: None)

    task = make_task("t1", [])
    ev.make_evaluator(CFG, "haiku", Mode.live, blind=True)([task])
    assert sent == [prepare(blank_like(task.image), LONG)]
