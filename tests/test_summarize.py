import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from pointbreak.attribution import summarize as mod
from pointbreak.config import ModelCfg, load_config
from pointbreak.harness.types import CacheMiss, Mode, Response

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
THREE = "One. Two! Three?"


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return load_config(CONFIG)


@pytest.fixture
def fake(monkeypatch):
    state = SimpleNamespace(questions=[], reply=THREE, error=None)

    class FakeClient:
        def __init__(self, cfg, backend, cache, mode):
            self.backend = backend

        async def ask(self, alias, task_id, image_png, question, system):
            if state.error:
                raise state.error
            state.questions.append((alias, task_id, image_png, question, self.backend))
            text = state.reply if task_id.startswith("summary:") else f"reasoning {task_id}"
            return Response(text=text, usage={}, cached=True, key="k")

    def build(family, x, index, global_seed):
        return SimpleNamespace(task_id=f"t{index}", image=None, question=f"q{index}")

    monkeypatch.setattr(mod, "Client", FakeClient)
    monkeypatch.setattr(mod, "make_backend", lambda provider: provider)
    monkeypatch.setattr(mod, "SqliteCache", lambda: None)
    monkeypatch.setattr(mod, "build_task", build)
    monkeypatch.setattr(mod, "prepare", lambda image, side: b"png")
    return state


def write_run(found: dict[str, dict[str, list[int]]]) -> None:
    report = {}
    for alias, classes in found.items():
        report[alias] = {
            n: {"count": len(i), "task_ids": [f"t{j}" for j in i]} for n, i in classes.items()
        }
        indices = sorted({j for i in classes.values() for j in i})
        folder = Path("runs") / "main" / alias
        folder.mkdir(parents=True)
        rows = [(j, 0.1, 0.2, 0.3, f"t{j}") for j in indices]
        columns = ["index", "x_pipes", "x_cross", "x_degr", "task_id"]
        pd.DataFrame(rows, columns=columns).to_parquet(folder / "calls.parquet")
    Path("reports").mkdir()
    Path("reports/attribution.json").write_text(json.dumps(report))


def summary_calls(fake) -> list[tuple]:
    return [q for q in fake.questions if q[1].startswith("summary:")]


def test_one_request_per_class(cfg, fake):
    write_run(
        {"haiku": {"valve_ignored": [1], "label_error": [], "other": [2]}, "luna": {"other": [3]}}
    )
    result = mod.run_summaries(cfg, "main", Mode.replay)
    assert list(result) == ["valve_ignored", "other"]
    calls = summary_calls(fake)
    assert [c[1] for c in calls] == ["summary:valve_ignored", "summary:other"]
    assert all(c[0] == "claude" and c[2] == b"" and c[4] == "anthropic" for c in calls)
    other = calls[1][3]
    assert "reasoning t2" in other and "reasoning t3" in other and "three sentences" in other
    vision = [q for q in fake.questions if not q[1].startswith("summary:")]
    assert ("haiku", "t1", b"png", "q1", "openrouter") in vision


def test_ten_example_cap(cfg, fake):
    write_run({"haiku": {"other": list(range(8))}, "luna": {"other": list(range(8, 12))}})
    mod.run_summaries(cfg, "main", Mode.replay)
    saved = json.loads(Path("reports/attribution_summaries.json").read_text())
    assert saved["other"]["examples"] == [f"t{i}" for i in range(10)]
    question = summary_calls(fake)[0][3]
    assert "reasoning t9" in question and "reasoning t10" not in question
    vision = [q for q in fake.questions if not q[1].startswith("summary:")]
    assert sorted(q[1] for q in vision) == sorted(f"t{i}" for i in range(10))


def test_summarize_caps_examples(cfg, fake):
    examples = [{"task_id": f"t{i}", "response": f"reasoning t{i}"} for i in range(12)]
    mod.summarize(cfg, {"other": examples}, Mode.replay)
    question = summary_calls(fake)[0][3]
    assert "reasoning t9" in question
    assert "reasoning t10" not in question and "reasoning t11" not in question


def test_missing_anthropic_alias(cfg, fake):
    cfg.models = {"haiku": ModelCfg(id="m", provider="openrouter")}
    with pytest.raises(ValueError, match="provider: anthropic"):
        mod.summarize(cfg, {"other": [{"task_id": "t1", "response": "r"}]}, Mode.replay)


def test_sentence_count_rejection(cfg, fake):
    fake.reply = "Only one sentence. And two."
    result = mod.summarize(cfg, {"other": [{"task_id": "t1", "response": "r"}]}, Mode.replay)
    assert result == {"other": fake.reply}
    lines = Path("reports/rejections.jsonl").read_text().splitlines()
    assert [json.loads(line)["kind"] for line in lines] == ["summary_length"]


def test_four_sentences_rejected(cfg, fake):
    fake.reply = "One. Two. Three. Four."
    mod.summarize(cfg, {"other": [{"task_id": "t1", "response": "r"}]}, Mode.replay)
    lines = Path("reports/rejections.jsonl").read_text().splitlines()
    assert [json.loads(line)["kind"] for line in lines] == ["summary_length"]


def test_three_sentences_not_rejected(cfg, fake):
    mod.summarize(cfg, {"other": [{"task_id": "t1", "response": "r"}]}, Mode.replay)
    assert not Path("reports/rejections.jsonl").exists()


def test_json_shape(cfg, fake):
    write_run({"haiku": {"valve_misread": [4, 5]}})
    mod.run_summaries(cfg, "main", Mode.replay)
    text = Path("reports/attribution_summaries.json").read_text()
    assert text.endswith("}\n")
    assert json.loads(text) == {
        "valve_misread": {"summary": THREE, "model_written": True, "examples": ["t4", "t5"]}
    }


def test_checklist(cfg, fake):
    write_run({"haiku": {"crossing_as_joint": [1, 2]}})
    mod.run_summaries(cfg, "main", Mode.replay)
    text = Path("reports/summary_check.md").read_text()
    assert THREE in text
    assert "- [ ] task t1 matches the image" in text
    assert "- [ ] task t2 matches the image" in text


def test_cache_miss_propagates(cfg, fake):
    fake.error = CacheMiss("claude summary:other")
    with pytest.raises(CacheMiss):
        mod.summarize(cfg, {"other": [{"task_id": "t1", "response": "r"}]}, Mode.replay)


def test_rebuilt_task_id_mismatch(cfg, fake, monkeypatch):
    write_run({"haiku": {"other": [1]}})

    def build(family, x, index, seed):
        return SimpleNamespace(task_id="t99", image=None, question="q")

    monkeypatch.setattr(mod, "build_task", build)
    with pytest.raises(ValueError, match="rebuilt as t99"):
        mod.run_summaries(cfg, "main", Mode.replay)


def test_task_missing_from_calls(cfg, fake):
    write_run({"haiku": {"other": [1]}})
    report = {"haiku": {"other": {"count": 1, "task_ids": ["t7"]}}}
    Path("reports/attribution.json").write_text(json.dumps(report))
    with pytest.raises(ValueError, match="haiku run main: task t7 missing"):
        mod.run_summaries(cfg, "main", Mode.replay)
