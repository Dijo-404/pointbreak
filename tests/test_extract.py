import json
from pathlib import Path

import pytest

from pointbreak.config import load_config
from pointbreak.harness.types import CacheMiss, Completion, Mode, Response
from pointbreak.phrasing import extract

CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"
SOURCE = "Why does my kitchen sink have no water after closing the valve?"
GOOD = {"category": "casual tone", "description": "Opens with a filler word and skips greetings."}
COPY = {
    "category": "pronouns",
    "description": "Says: my kitchen sink have no water after a repair.",
}


class MemoryCache(dict):
    def put(self, key, model, task_id, response, usage):
        self[key] = Response(text=response, usage=usage, cached=False, key=key)


@pytest.fixture
def cfg():
    return load_config(CONFIG)


@pytest.fixture
def root(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    for i, text in enumerate([SOURCE, "How do I fix a leaking tap?"]):
        page = {"url": f"https://example.test/{i}", "crawl_date": "2026-12-04", "text": text}
        (raw / f"{i}.json").write_text(json.dumps(page))
    (tmp_path / "sources.jsonl").write_text('{"url": "https://example.test/0"}\n')
    return tmp_path


@pytest.fixture
def fake(monkeypatch):
    class Backend:
        name = "fake"
        reply = json.dumps([GOOD, COPY])
        calls: list[tuple] = []

        async def complete(self, model, system, question, image_png, settings):
            self.calls.append((model, system, question, image_png, settings))
            return Completion(text=self.reply, usage={})

    Backend.calls = []
    cache = MemoryCache()
    rejected = []
    monkeypatch.setattr(extract, "make_backend", lambda provider: Backend())
    monkeypatch.setattr(extract, "SqliteCache", lambda: cache)
    monkeypatch.setattr(extract, "log_rejection", lambda *args: rejected.append(args))
    Backend.rejected = rejected
    return Backend


def test_writes_patterns_and_rejects_copies(cfg, root, fake):
    patterns = extract.extract_patterns(cfg, Mode.record, root)
    assert patterns == [GOOD]
    assert fake.rejected == [("phrasing_copy", None, COPY["description"])]
    text = (root / "patterns.json").read_text()
    assert text == json.dumps([GOOD], indent=2, sort_keys=True) + "\n"


def test_makes_one_claude_call_with_every_page_and_no_image(cfg, root, fake):
    extract.extract_patterns(cfg, Mode.record, root)
    [(model, system, question, image, settings)] = fake.calls
    assert model == cfg.models["claude"].id
    assert image == b""
    assert SOURCE in question and "leaking tap" in question
    assert settings["temperature"] == cfg.settings.temperature
    for word in ("casual", "context", "pronoun", "fixture", "multi-part", "JSON"):
        assert word.lower() in system.lower()
    assert "at most" in system.lower()


def test_replays_from_the_cache_without_a_second_call(cfg, root, fake):
    extract.extract_patterns(cfg, Mode.record, root)
    assert extract.extract_patterns(cfg, Mode.replay, root) == [GOOD]
    assert len(fake.calls) == 1


def test_replay_miss_raises(cfg, root, fake):
    with pytest.raises(CacheMiss):
        extract.extract_patterns(cfg, Mode.replay, root)
    assert fake.calls == []


def test_accepts_a_fenced_json_reply(cfg, root, fake):
    fake.reply = "```json\n" + json.dumps([GOOD]) + "\n```"
    assert extract.extract_patterns(cfg, Mode.record, root) == [GOOD]


@pytest.mark.parametrize(
    "reply",
    [
        "not json",
        json.dumps({"category": "a", "description": "b"}),
        json.dumps(["text"]),
        json.dumps([{"category": "a"}]),
        json.dumps([{"category": "a", "description": 3}]),
    ],
)
def test_bad_reply_raises_and_writes_nothing(cfg, root, fake, reply):
    fake.reply = reply
    with pytest.raises(ValueError):
        extract.extract_patterns(cfg, Mode.record, root)
    assert not (root / "patterns.json").exists()


@pytest.mark.parametrize("missing", ["raw", "sources.jsonl", "pages"])
def test_missing_inputs_raise_before_any_call(cfg, root, fake, missing):
    if missing == "sources.jsonl":
        (root / missing).unlink()
    else:
        for page in (root / "raw").iterdir():
            page.unlink()
        if missing == "raw":
            (root / "raw").rmdir()
    with pytest.raises(FileNotFoundError):
        extract.extract_patterns(cfg, Mode.record, root)
    assert fake.calls == []
