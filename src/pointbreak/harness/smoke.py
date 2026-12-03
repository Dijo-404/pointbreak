import asyncio

import httpx
from PIL import Image

from ..config import Config
from ..io import png_bytes
from .backends import make_backend
from .client import Client
from .types import BudgetExceeded, CacheMiss, Mode, Response

QUESTION = "Reply with the single word OK."
SYSTEM = "You are a connectivity check."
TASK_ID = "smoke"


class MemoryCache:
    def __init__(self):
        self.rows: dict[str, Response] = {}

    def get(self, key: str) -> Response | None:
        return self.rows.get(key)

    def put(self, key: str, model: str, task_id: str, response: str, usage: dict) -> None:
        self.rows[key] = Response(text=response, usage=usage, cached=False, key=key)


def _line(text: str) -> str:
    return " ".join(text.split())


def _error(exc: Exception) -> str:
    if isinstance(exc, httpx.HTTPStatusError):
        return f"HTTP {exc.response.status_code}"
    if isinstance(exc, CacheMiss):
        return "no cached response for this request"
    if isinstance(exc, (BudgetExceeded, RuntimeError)):
        return _line(str(exc)) or type(exc).__name__
    return _line(f"{type(exc).__name__}: {exc}")


async def _check(cfg: Config, alias: str, mode: Mode) -> dict:
    model = cfg.models.get(alias)
    if model is None:
        return {
            "ok": False,
            "id": None,
            "provider": None,
            "error": f"unknown alias {alias!r}: not in config models",
        }
    result = {"ok": False, "id": model.id, "provider": model.provider, "error": None}
    try:
        backend = make_backend(model.provider)
        image = png_bytes(Image.new("RGB", (64, 64), "white"))
        client = Client(cfg, backend, MemoryCache(), mode)
        reply = await client.ask(alias, TASK_ID, image, QUESTION, SYSTEM)
    except Exception as exc:
        result["error"] = _error(exc)
        return result
    if "ok" in reply.text.lower():
        result["ok"] = True
    else:
        result["error"] = _line(f"unexpected reply: {reply.text[:80]}")
    return result


def run_smoke(cfg: Config, aliases: list[str], mode: Mode) -> dict:
    async def gather():
        return await asyncio.gather(*(_check(cfg, alias, mode) for alias in aliases))

    return dict(zip(aliases, asyncio.run(gather())))
