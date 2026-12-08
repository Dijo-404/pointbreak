import base64
import os

import httpx

from .types import Backend, Completion

TIMEOUT = 120.0
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"


def _key(var: str) -> str:
    value = os.environ.get(var)
    if not value:
        raise RuntimeError(f"{var} is not set")
    return value


def _b64(image_png: bytes) -> str:
    return base64.b64encode(image_png).decode()


def _usage(raw: dict, fields: dict[str, str]) -> dict:
    return {ours: raw[theirs] for theirs, ours in fields.items() if raw.get(theirs) is not None}


def _chat_body(model: str, system: str, question: str, image_png: bytes, settings: dict) -> dict:
    content = [{"type": "text", "text": question}]
    if image_png:
        content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{_b64(image_png)}"}}
        )
    return {
        "model": model,
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": content},
        ],
    }


class _Provider:
    def __init__(self, client: httpx.AsyncClient | None = None):
        self.client = client

    async def _post(self, url: str, headers: dict, body: dict) -> dict:
        owned = self.client is None
        client = httpx.AsyncClient(timeout=TIMEOUT) if owned else self.client
        try:
            response = await client.post(url, headers=headers, json=body)
        finally:
            if owned:
                await client.aclose()
        response.raise_for_status()
        return response.json()


class OpenRouter(_Provider):
    name = "openrouter"

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        headers = {"Authorization": f"Bearer {_key('OPENROUTER_API_KEY')}"}
        body = _chat_body(model, system, question, image_png, settings)
        data = await self._post(OPENROUTER_URL, headers, body)
        usage = _usage(
            {**(data.get("usage") or {}), "finish_reason": data["choices"][0].get("finish_reason")},
            {
                "prompt_tokens": "prompt_tokens",
                "completion_tokens": "completion_tokens",
                "cost": "cost",
                "finish_reason": "finish_reason",
            },
        )
        return Completion(text=data["choices"][0]["message"].get("content") or "", usage=usage)


class Anthropic(_Provider):
    name = "anthropic"

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        headers = {
            "x-api-key": _key("ANTHROPIC_API_KEY"),
            "anthropic-version": "2023-06-01",
        }
        content = []
        if image_png:
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": _b64(image_png),
                    },
                }
            )
        content.append({"type": "text", "text": question})
        body = {
            "model": model,
            "max_tokens": settings["max_tokens"],
            "system": system,
            "messages": [{"role": "user", "content": content}],
        }
        data = await self._post(ANTHROPIC_URL, headers, body)
        text = "".join(block["text"] for block in data["content"] if block.get("type") == "text")
        usage = _usage(
            {**(data.get("usage") or {}), "stop_reason": data.get("stop_reason")},
            {
                "input_tokens": "prompt_tokens",
                "output_tokens": "completion_tokens",
                "stop_reason": "finish_reason",
            },
        )
        return Completion(text=text, usage=usage)


class OpenAI(_Provider):
    name = "openai"

    async def complete(
        self, model: str, system: str, question: str, image_png: bytes, settings: dict
    ) -> Completion:
        headers = {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"}
        body = _chat_body(model, system, question, image_png, settings)
        data = await self._post(OPENAI_URL, headers, body)
        usage = _usage(
            {**(data.get("usage") or {}), "finish_reason": data["choices"][0].get("finish_reason")},
            {
                "prompt_tokens": "prompt_tokens",
                "completion_tokens": "completion_tokens",
                "finish_reason": "finish_reason",
            },
        )
        return Completion(text=data["choices"][0]["message"].get("content") or "", usage=usage)


BACKENDS: dict[str, type[_Provider]] = {
    "openrouter": OpenRouter,
    "anthropic": Anthropic,
    "openai": OpenAI,
}


def make_backend(provider: str, client: httpx.AsyncClient | None = None) -> Backend:
    if provider not in BACKENDS:
        raise ValueError(f"unknown provider: {provider}")
    return BACKENDS[provider](client)
