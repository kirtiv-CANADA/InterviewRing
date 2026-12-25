import asyncio
import json

import httpx
import pytest

from app.integrations.llm_client import AnthropicClient, GeminiClient, LLMError


def test_anthropic_request_and_response():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.headers["x-api-key"] == "k"
        assert body["system"] == "sys" and body["model"] == "m"
        return httpx.Response(200, json={"content": [{"type": "text", "text": "Hello there"}]})

    client = AnthropicClient("k", "m", transport=httpx.MockTransport(handler))
    assert asyncio.run(client.generate("sys", [{"role": "user", "content": "hi"}])) == "Hello there"


def test_anthropic_error_becomes_llm_error():
    client = AnthropicClient("k", "m", transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(LLMError):
        asyncio.run(client.generate("sys", [{"role": "user", "content": "hi"}]))


def test_gemini_request_and_response():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert request.url.path.endswith("/gemini-test:generateContent")
        assert request.headers["x-goog-api-key"] == "k"
        assert body["contents"][0]["role"] == "user"
        assert body["systemInstruction"]["parts"][0]["text"] == "sys"
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "Hi from Gemini"}]}}]})

    client = GeminiClient("k", "gemini-test", transport=httpx.MockTransport(handler))
    assert asyncio.run(client.generate("sys", [{"role": "user", "content": "hi"}])) == "Hi from Gemini"


def test_gemini_empty_response_raises():
    client = GeminiClient("k", "m", transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"candidates": []})))
    with pytest.raises(LLMError):
        asyncio.run(client.generate("sys", [{"role": "user", "content": "hi"}]))
