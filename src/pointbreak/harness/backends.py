import httpx

from .types import Backend, Completion


class OpenRouter:
    name = "openrouter"

    def __init__(self, client: httpx.AsyncClient | None = None):
        raise NotImplementedError

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        raise NotImplementedError


class Anthropic:
    name = "anthropic"

    def __init__(self, client: httpx.AsyncClient | None = None):
        raise NotImplementedError

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        raise NotImplementedError


class OpenAI:
    name = "openai"

    def __init__(self, client: httpx.AsyncClient | None = None):
        raise NotImplementedError

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        raise NotImplementedError


def make_backend(provider: str, client: httpx.AsyncClient | None = None) -> Backend:
    raise NotImplementedError
