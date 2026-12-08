import asyncio

import httpx
import pytest

from pointbreak.config import load_config
from pointbreak.harness import client as client_mod
from pointbreak.harness.cache import cache_key
from pointbreak.harness.client import Client
from pointbreak.harness.types import BudgetExceeded, CacheMiss, Completion, Mode, Response


class FakeBackend:
    name = "fake"

    def __init__(self, script=(), cost=0.0, delay=0.0):
        self.script = list(script)
        self.cost = cost
        self.delay = delay
        self.calls = 0
        self.in_flight = 0
        self.peak = 0
        self.last_args = None

    async def complete(self, model, system, question, image_png, settings):
        self.calls += 1
        self.last_args = (model, system, question, image_png, settings)
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            if not self.script:
                return Completion("ok", {"cost": self.cost})
            item = self.script.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        finally:
            self.in_flight -= 1


class FakeCache:
    def __init__(self):
        self.rows = {}
        self.puts = 0

    def get(self, key):
        return self.rows.get(key)

    def put(self, key, model, task_id, response, usage):
        self.puts += 1
        self.rows[key] = Response(text=response, usage=usage, cached=True, key=key)


@pytest.fixture(autouse=True)
def no_backoff(monkeypatch):
    monkeypatch.setattr(Client, "BACKOFF_BASE_S", 0.0)


def make_cfg(max_calls=900, max_usd=15.0, concurrency=4, max_retries=5):
    cfg = load_config()
    return cfg.model_copy(
        update={
            "budget": cfg.budget.model_copy(update={"max_calls": max_calls, "max_usd": max_usd}),
            "harness": cfg.harness.model_copy(
                update={"concurrency": concurrency, "max_retries": max_retries}
            ),
        }
    )


def expected_key(cfg, alias, image, question):
    model = cfg.models[alias]
    settings = {**cfg.settings.model_dump(), "provider": model.provider}
    return cache_key(model.id, settings, cfg.prompt_version, image, question)


def ask(client, alias="haiku", task_id="t1", image=b"img", question="q"):
    return asyncio.run(client.ask(alias, task_id, image, question, "sys"))


def status_error(code):
    request = httpx.Request("POST", "https://example.test")
    response = httpx.Response(code, request=request)
    return httpx.HTTPStatusError("failed", request=request, response=response)


def test_record_miss_stores_then_hit_is_served():
    cfg = make_cfg()
    backend = FakeBackend([Completion("A", {"cost": 0.1})])
    cache = FakeCache()
    first = ask(Client(cfg, backend, cache, Mode.record))
    assert (first.text, first.cached) == ("A", False)
    assert first.key == expected_key(cfg, "haiku", b"img", "q")
    assert (backend.calls, cache.puts) == (1, 1)
    assert backend.last_args == (
        cfg.models["haiku"].id,
        "sys",
        "q",
        b"img",
        cfg.settings.model_dump(),
    )

    second = ask(Client(cfg, backend, cache, Mode.record))
    assert (second.text, second.cached, second.key) == ("A", True, first.key)
    assert backend.calls == 1


def test_replay_hit_is_served_without_backend():
    cfg = make_cfg()
    cache = FakeCache()
    ask(Client(cfg, FakeBackend([Completion("A", {})]), cache, Mode.record))
    backend = FakeBackend()
    hit = ask(Client(cfg, backend, cache, Mode.replay))
    assert (hit.text, hit.cached) == ("A", True)
    assert backend.calls == 0


def test_replay_miss_raises_cache_miss_and_writes_nothing():
    cfg = make_cfg()
    backend = FakeBackend()
    cache = FakeCache()
    key = expected_key(cfg, "haiku", b"img", "q")
    with pytest.raises(CacheMiss, match=f"haiku t1 {key[:12]}"):
        ask(Client(cfg, backend, cache, Mode.replay))
    assert backend.calls == 0
    assert cache.puts == 0


def test_live_calls_backend_and_leaves_cache_unchanged():
    cfg = make_cfg()
    cache = FakeCache()
    key = expected_key(cfg, "haiku", b"img", "q")
    cache.rows[key] = Response(text="old", usage={}, cached=True, key=key)
    backend = FakeBackend([Completion("new", {})])
    result = ask(Client(cfg, backend, cache, Mode.live))
    assert (result.text, result.cached, result.key) == ("new", False, key)
    assert backend.calls == 1
    assert cache.rows[key].text == "old"
    assert cache.puts == 0


def test_unknown_alias_raises_value_error():
    client = Client(make_cfg(), FakeBackend(), FakeCache(), Mode.live)
    with pytest.raises(ValueError, match="nope"):
        ask(client, alias="nope")


def test_retries_rate_limit_then_succeeds():
    backend = FakeBackend([status_error(429), status_error(429), Completion("ok", {})])
    result = ask(Client(make_cfg(), backend, FakeCache(), Mode.live))
    assert result.text == "ok"
    assert backend.calls == 3


def test_server_error_on_every_attempt_raises_after_max_retries():
    cfg = make_cfg(max_retries=5)
    backend = FakeBackend([status_error(500)] * 6)
    with pytest.raises(httpx.HTTPStatusError):
        ask(Client(cfg, backend, FakeCache(), Mode.live))
    assert backend.calls == 6


def test_client_error_is_not_retried():
    backend = FakeBackend([status_error(400)])
    with pytest.raises(httpx.HTTPStatusError):
        ask(Client(make_cfg(), backend, FakeCache(), Mode.live))
    assert backend.calls == 1


def test_timeout_is_retried():
    backend = FakeBackend([httpx.ReadTimeout("slow"), Completion("ok", {})])
    result = ask(Client(make_cfg(), backend, FakeCache(), Mode.live))
    assert result.text == "ok"
    assert backend.calls == 2


def test_backoff_doubles_before_each_retry(monkeypatch):
    sleeps = []

    async def record_sleep(seconds):
        sleeps.append(seconds)

    monkeypatch.setattr(Client, "BACKOFF_BASE_S", 0.5)
    monkeypatch.setattr(client_mod.asyncio, "sleep", record_sleep)
    backend = FakeBackend([status_error(500)] * 3)
    with pytest.raises(httpx.HTTPStatusError):
        ask(Client(make_cfg(max_retries=2), backend, FakeCache(), Mode.live))
    assert sleeps == [0.5, 1.0]


def test_concurrency_never_exceeds_limit():
    cfg = make_cfg(concurrency=4)
    backend = FakeBackend(delay=0.01)
    client = Client(cfg, backend, FakeCache(), Mode.live)

    async def run_all():
        await asyncio.gather(
            *(client.ask("haiku", f"t{i}", b"img", f"q{i}", "sys") for i in range(12))
        )

    asyncio.run(run_all())
    assert backend.calls == 12
    assert backend.peak == 4


def test_concurrency_survives_several_event_loops():
    cfg = make_cfg(concurrency=2)
    backend = FakeBackend(delay=0.01)
    client = Client(cfg, backend, FakeCache(), Mode.live)

    async def batch(tag):
        await asyncio.gather(
            *(client.ask("haiku", f"{tag}{i}", b"img", f"{tag}{i}", "sys") for i in range(6))
        )

    for tag in "abc":
        asyncio.run(batch(tag))
    assert backend.calls == 18
    assert backend.peak == 2


def test_budget_stops_after_max_calls():
    cfg = make_cfg(max_calls=2)
    backend = FakeBackend()
    client = Client(cfg, backend, FakeCache(), Mode.record)

    async def run_three():
        await client.ask("haiku", "t1", b"img", "q1", "sys")
        await client.ask("haiku", "t2", b"img", "q2", "sys")
        with pytest.raises(BudgetExceeded):
            await client.ask("haiku", "t3", b"img", "q3", "sys")

    asyncio.run(run_three())
    assert client.calls == 2
    assert backend.calls == 2


def test_budget_stops_when_cost_reaches_max_usd():
    cfg = make_cfg(max_usd=1.0)
    backend = FakeBackend(cost=0.5)
    client = Client(cfg, backend, FakeCache(), Mode.live)

    async def run_three():
        await client.ask("haiku", "t1", b"img", "q1", "sys")
        await client.ask("haiku", "t2", b"img", "q2", "sys")
        with pytest.raises(BudgetExceeded):
            await client.ask("haiku", "t3", b"img", "q3", "sys")

    asyncio.run(run_three())
    assert backend.calls == 2


def test_cache_hits_do_not_count_against_budget():
    cfg = make_cfg(max_calls=1)
    client = Client(cfg, FakeBackend(), FakeCache(), Mode.record)

    async def run():
        await client.ask("haiku", "t1", b"img", "q", "sys")
        hit = await client.ask("haiku", "t1", b"img", "q", "sys")
        assert hit.cached is True
        with pytest.raises(BudgetExceeded):
            await client.ask("haiku", "t2", b"img", "other", "sys")

    asyncio.run(run())
