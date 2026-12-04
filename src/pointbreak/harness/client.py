import asyncio

import httpx

from ..config import Config
from .cache import cache_key
from .types import Backend, BudgetExceeded, Cache, CacheMiss, Completion, Mode, Response


class Client:
    """Gateway for every model call.

    The budget is checked before each backend attempt, so concurrent calls can
    overshoot max_calls or max_usd by up to concurrency - 1 attempts.
    """

    BACKOFF_BASE_S = 1.0

    def __init__(self, cfg: Config, backend: Backend, cache: Cache, mode: Mode):
        self.cfg = cfg
        self.backend = backend
        self.cache = cache
        self.mode = mode
        self._sem: asyncio.Semaphore | None = None
        self._sem_loop: asyncio.AbstractEventLoop | None = None
        self.calls = 0
        self.cost_usd = 0.0

    def _semaphore(self) -> asyncio.Semaphore:
        loop = asyncio.get_running_loop()
        if self._sem_loop is not loop:
            self._sem = asyncio.Semaphore(self.cfg.harness.concurrency)
            self._sem_loop = loop
        return self._sem

    async def ask(
        self, alias: str, task_id: str, image_png: bytes, question: str, system: str
    ) -> Response:
        if alias not in self.cfg.models:
            raise ValueError(f"unknown model alias: {alias}")
        model = self.cfg.models[alias]
        settings = self.cfg.settings.model_dump()
        key = cache_key(
            model.id,
            {**settings, "provider": model.provider},
            self.cfg.prompt_version,
            image_png,
            question,
        )
        if self.mode != Mode.live:
            hit = self.cache.get(key)
            if hit is not None:
                return Response(text=hit.text, usage=hit.usage, cached=True, key=key)
            if self.mode == Mode.replay:
                raise CacheMiss(f"{alias} {task_id} {key[:12]}")
        completion = await self._complete(model.id, system, question, image_png, settings)
        if self.mode == Mode.record:
            self.cache.put(key, model.id, task_id, completion.text, completion.usage)
        return Response(text=completion.text, usage=completion.usage, cached=False, key=key)

    async def _complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        retries = self.cfg.harness.max_retries
        for n in range(retries + 1):
            if n:
                await asyncio.sleep(self.BACKOFF_BASE_S * 2 ** (n - 1))
            try:
                return await self._attempt(model, system, question, image_png, settings)
            except (httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                if not _transient(exc) or n == retries:
                    raise
        raise AssertionError("unreachable")

    async def _attempt(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        async with self._semaphore():
            budget = self.cfg.budget
            if self.calls >= budget.max_calls or self.cost_usd >= budget.max_usd:
                raise BudgetExceeded(f"calls={self.calls} cost_usd={self.cost_usd:.4f}")
            completion = await self.backend.complete(model, system, question, image_png, settings)
        self.calls += 1
        self.cost_usd += completion.usage.get("cost", 0.0)
        return completion


def _transient(exc: httpx.TimeoutException | httpx.HTTPStatusError) -> bool:
    if isinstance(exc, httpx.TimeoutException):
        return True
    code = exc.response.status_code
    return code == 429 or code >= 500
