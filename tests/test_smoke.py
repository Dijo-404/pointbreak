import io
from pathlib import Path

import httpx
import pytest
from PIL import Image

from pointbreak.config import load_config
from pointbreak.harness import smoke
from pointbreak.harness.types import BudgetExceeded, CacheMiss, Mode, Response

ROOT = Path(__file__).resolve().parents[1]
ALIASES = ["haiku", "luna", "codex"]


@pytest.fixture
def cfg():
    return load_config(ROOT / "config.yaml")


def install(monkeypatch, reply=lambda alias, text: "OK", bad_providers=(), seen=None, caches=None):
    class FakeBackend:
        def __init__(self, provider):
            self.provider = provider

    class FakeClient:
        def __init__(self, cfg, backend, cache, mode):
            self.mode = mode
            if caches is not None:
                caches.append(type(cache))

        async def ask(self, alias, task_id, image_png, question, system):
            if seen is not None:
                seen.append((alias, task_id, image_png, question, system, self.mode))
            return Response(text=reply(alias, task_id), usage={}, cached=False, key="fake")

    def fake_make_backend(provider, client=None):
        if provider in bad_providers:
            raise ValueError(f"unknown provider {provider}")
        return FakeBackend(provider)

    monkeypatch.setattr(smoke, "make_backend", fake_make_backend)
    monkeypatch.setattr(smoke, "Client", FakeClient)


def test_all_aliases_answer(monkeypatch, cfg):
    install(monkeypatch)
    out = smoke.run_smoke(cfg, ALIASES, Mode.live)
    assert set(out) == set(ALIASES)
    for alias in ALIASES:
        assert out[alias] == {
            "ok": True,
            "id": cfg.models[alias].id,
            "provider": cfg.models[alias].provider,
            "error": None,
        }


def test_unknown_alias_names_itself(monkeypatch, cfg):
    install(monkeypatch)
    out = smoke.run_smoke(cfg, ["nope"], Mode.live)
    assert out["nope"]["ok"] is False
    assert out["nope"]["id"] is None
    assert out["nope"]["provider"] is None
    assert "nope" in out["nope"]["error"]


def test_unknown_provider_fails_only_its_alias(monkeypatch, cfg):
    cfg.models["codex"].provider = "openai"
    install(monkeypatch, bad_providers=("openai",))
    out = smoke.run_smoke(cfg, ALIASES, Mode.live)
    assert out["haiku"]["ok"] is True
    assert out["luna"]["ok"] is True
    assert out["codex"]["ok"] is False
    assert out["codex"]["id"] == cfg.models["codex"].id
    assert out["codex"]["provider"] == "openai"
    assert out["codex"]["error"] == "ValueError: unknown provider openai"


def test_http_status_error(monkeypatch, cfg):
    request = httpx.Request("POST", "https://example.test/chat")
    response = httpx.Response(500, request=request)

    def reply(alias, task_id):
        if alias == "haiku":
            raise httpx.HTTPStatusError("boom", request=request, response=response)
        return "OK"

    install(monkeypatch, reply=reply)
    out = smoke.run_smoke(cfg, ["haiku"], Mode.live)
    assert out["haiku"]["ok"] is False
    assert out["haiku"]["error"] == "HTTP 500"


def test_unexpected_reply_is_truncated(monkeypatch, cfg):
    install(monkeypatch, reply=lambda alias, task_id: "x" * 200)
    out = smoke.run_smoke(cfg, ["haiku"], Mode.live)
    assert out["haiku"]["ok"] is False
    assert out["haiku"]["error"].startswith("unexpected reply: ")
    assert len(out["haiku"]["error"]) == len("unexpected reply: ") + 80


def test_missing_key_message_passes_through(monkeypatch, cfg):
    def reply(alias, task_id):
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    install(monkeypatch, reply=reply)
    out = smoke.run_smoke(cfg, ["haiku"], Mode.live)
    assert out["haiku"]["ok"] is False
    assert out["haiku"]["error"] == "OPENROUTER_API_KEY is not set"


def test_cache_miss_and_budget_messages(monkeypatch, cfg):
    def reply(alias, task_id):
        if alias == "haiku":
            raise CacheMiss("miss")
        raise BudgetExceeded("max_calls reached")

    install(monkeypatch, reply=reply)
    out = smoke.run_smoke(cfg, ["haiku", "luna"], Mode.replay)
    assert out["haiku"]["error"] == "no cached response for this request"
    assert out["luna"]["error"] == "max_calls reached"


def test_other_errors_name_their_type(monkeypatch, cfg):
    def reply(alias, task_id):
        raise ConnectionError("network down")

    install(monkeypatch, reply=reply)
    out = smoke.run_smoke(cfg, ["haiku"], Mode.live)
    assert out["haiku"]["error"] == "ConnectionError: network down"


def test_request_is_blank_png_with_mode(monkeypatch, cfg):
    seen = []
    install(monkeypatch, seen=seen)
    smoke.run_smoke(cfg, ["haiku"], Mode.replay)
    alias, task_id, image_png, question, system, mode = seen[0]
    assert (alias, task_id, mode) == ("haiku", "smoke", Mode.replay)
    assert question == "Reply with the single word OK."
    assert system == "You are a connectivity check."
    image = Image.open(io.BytesIO(image_png))
    assert image.size == (64, 64)
    assert image.convert("RGB").getpixel((0, 0)) == (255, 255, 255)


def test_no_cache_directory_created(monkeypatch, cfg, tmp_path):
    caches = []
    install(monkeypatch, caches=caches)
    monkeypatch.chdir(tmp_path)
    out = smoke.run_smoke(cfg, ALIASES, Mode.live)
    assert all(result["ok"] for result in out.values())
    assert caches == [smoke.MemoryCache] * len(ALIASES)
    assert not (tmp_path / "cache").exists()


def test_sqlite_cache_never_imported():
    assert "SqliteCache" not in vars(smoke)
