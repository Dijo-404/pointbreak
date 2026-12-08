import asyncio
import base64
import json

import httpx
import pytest

from pointbreak.harness import backends
from pointbreak.harness.backends import Anthropic, OpenAI, OpenRouter, make_backend
from pointbreak.harness.types import Completion

PNG = b"\x89PNG\r\n\x1a\nimage-bytes"
SETTINGS = {"temperature": 0, "max_tokens": 600, "image_long_side": 1024}
OPENROUTER_OK = {
    "choices": [{"message": {"content": "ANSWER: F1"}}],
    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.002},
}
ANTHROPIC_OK = {
    "content": [{"type": "text", "text": "ANSWER: "}, {"type": "text", "text": "F1"}],
    "usage": {"input_tokens": 11, "output_tokens": 6},
}
OPENAI_OK = {
    "choices": [{"message": {"content": "ANSWER: F3"}}],
    "usage": {"prompt_tokens": 12, "completion_tokens": 7},
}
CASES = [(OpenRouter, OPENROUTER_OK), (Anthropic, ANTHROPIC_OK), (OpenAI, OPENAI_OK)]


@pytest.fixture(autouse=True)
def keys(monkeypatch):
    for var in ("OPENROUTER_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        monkeypatch.setenv(var, "test-key")


def mock_client(payload, status=200, sent=None):
    def handler(request):
        if sent is not None:
            sent.append(request)
        return httpx.Response(status, json=payload)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


def call(backend, image=PNG, question="Which valves?"):
    return asyncio.run(backend.complete("m-1", "system text", question, image, SETTINGS))


def parts(body):
    contents = [m["content"] for m in body["messages"] if isinstance(m["content"], list)]
    return [part for content in contents for part in content]


def test_openrouter_request_shape():
    sent = []
    call(OpenRouter(mock_client(OPENROUTER_OK, sent=sent)))
    request = sent[0]
    body = json.loads(request.content)
    assert str(request.url) == "https://openrouter.ai/api/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer test-key"
    assert body["model"] == "m-1"
    assert body["temperature"] == 0
    assert body["max_tokens"] == 600
    system, user = body["messages"]
    assert system == {"role": "system", "content": "system text"}
    text, image = user["content"]
    assert text == {"type": "text", "text": "Which valves?"}
    assert image["type"] == "image_url"
    url = image["image_url"]["url"]
    assert url.startswith("data:image/png;base64,")
    assert base64.b64decode(url.split(",", 1)[1]) == PNG


def test_anthropic_request_shape():
    sent = []
    call(Anthropic(mock_client(ANTHROPIC_OK, sent=sent)))
    request = sent[0]
    body = json.loads(request.content)
    assert str(request.url) == "https://api.anthropic.com/v1/messages"
    assert request.headers["x-api-key"] == "test-key"
    assert request.headers["anthropic-version"] == "2023-06-01"
    assert body["model"] == "m-1"
    assert body["max_tokens"] == 600
    assert "temperature" not in body
    assert body["system"] == "system text"
    image, text = body["messages"][0]["content"]
    assert image["type"] == "image"
    assert image["source"]["type"] == "base64"
    assert image["source"]["media_type"] == "image/png"
    assert base64.b64decode(image["source"]["data"]) == PNG
    assert text == {"type": "text", "text": "Which valves?"}


def test_openai_request_shape():
    sent = []
    call(OpenAI(mock_client(OPENAI_OK, sent=sent)))
    request = sent[0]
    body = json.loads(request.content)
    assert str(request.url) == "https://api.openai.com/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer test-key"
    assert body["temperature"] == 0
    assert body["max_tokens"] == 600
    assert body["messages"][0] == {"role": "system", "content": "system text"}
    text, image = body["messages"][1]["content"]
    assert text["text"] == "Which valves?"
    url = image["image_url"]["url"]
    assert base64.b64decode(url.split(",", 1)[1]) == PNG


def test_openrouter_parses_text_and_usage():
    result = call(OpenRouter(mock_client(OPENROUTER_OK)))
    assert result == Completion(
        text="ANSWER: F1",
        usage={"prompt_tokens": 10, "completion_tokens": 5, "cost": 0.002},
    )


def test_anthropic_parses_text_and_usage():
    result = call(Anthropic(mock_client(ANTHROPIC_OK)))
    assert result == Completion(
        text="ANSWER: F1",
        usage={"prompt_tokens": 11, "completion_tokens": 6},
    )


def test_openai_parses_text_and_usage():
    result = call(OpenAI(mock_client(OPENAI_OK)))
    assert result == Completion(
        text="ANSWER: F3",
        usage={"prompt_tokens": 12, "completion_tokens": 7},
    )


def test_finish_reason_recorded_in_usage():
    openai_style = {
        "choices": [{"message": {"content": "x"}, "finish_reason": "length"}],
        "usage": {"prompt_tokens": 3, "completion_tokens": 6000},
    }
    anthropic_style = {
        "content": [{"type": "text", "text": "x"}],
        "usage": {"input_tokens": 3, "output_tokens": 6000},
        "stop_reason": "max_tokens",
    }
    for backend in (OpenRouter, OpenAI):
        assert call(backend(mock_client(openai_style))).usage["finish_reason"] == "length"
    assert call(Anthropic(mock_client(anthropic_style))).usage["finish_reason"] == "max_tokens"


def test_usage_key_omitted_when_provider_does_not_report_it():
    payload = {"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": 3}}
    assert call(OpenRouter(mock_client(payload))).usage == {"prompt_tokens": 3}
    assert call(OpenAI(mock_client({"choices": [{"message": {"content": "x"}}]}))).usage == {}


@pytest.mark.parametrize("backend_cls", [OpenRouter, OpenAI])
def test_null_content_becomes_empty_text(backend_cls):
    payload = {"choices": [{"message": {"content": None}}]}
    assert call(backend_cls(mock_client(payload))).text == ""


@pytest.mark.parametrize("backend_cls, payload", CASES)
def test_empty_image_sends_no_image_part(backend_cls, payload):
    sent = []
    call(backend_cls(mock_client(payload, sent=sent)), image=b"")
    sent_parts = parts(json.loads(sent[0].content))
    assert [p for p in sent_parts if p["type"] in ("image_url", "image")] == []
    assert any(p.get("text") == "Which valves?" for p in sent_parts)


KEY_VARS = {
    "openrouter": "OPENROUTER_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
}


@pytest.mark.parametrize("backend_cls, payload", CASES)
def test_missing_key_raises_at_complete_not_construction(backend_cls, payload, monkeypatch):
    var = KEY_VARS[backend_cls.name]
    monkeypatch.delenv(var)
    backend = backend_cls(mock_client(payload))
    with pytest.raises(RuntimeError, match=f"{var} is not set"):
        call(backend)


@pytest.mark.parametrize("backend_cls, payload", CASES)
@pytest.mark.parametrize("status", [429, 500])
def test_http_errors_propagate(backend_cls, payload, status):
    with pytest.raises(httpx.HTTPStatusError) as info:
        call(backend_cls(mock_client(payload, status=status)))
    assert info.value.response.status_code == status


def test_make_backend_returns_matching_class_and_passes_client_through():
    client = mock_client({})
    for name, cls in [("openrouter", OpenRouter), ("anthropic", Anthropic), ("openai", OpenAI)]:
        backend = make_backend(name, client)
        assert isinstance(backend, cls)
        assert backend.name == name
        assert backend.client is client


def test_make_backend_rejects_unknown_provider():
    with pytest.raises(ValueError, match="gemini"):
        make_backend("gemini")


def test_constructing_a_backend_needs_no_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    assert OpenRouter().client is None


def test_without_injected_client_each_call_uses_its_own_client(monkeypatch):
    made = []
    real = httpx.AsyncClient

    def factory(**kwargs):
        client = real(
            transport=httpx.MockTransport(lambda r: httpx.Response(200, json=OPENROUTER_OK)),
            **kwargs,
        )
        made.append(client)
        return client

    monkeypatch.setattr(backends.httpx, "AsyncClient", factory)
    backend = OpenRouter()
    call(backend)
    call(backend)
    assert len(made) == 2
    assert all(client.is_closed for client in made)
    assert made[0].timeout.read == 120.0
