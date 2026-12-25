"""Thin, provider-agnostic LLM client.

Responsibility: one async `generate()` call for any provider. Voice calls need
low latency, so there is a short timeout; callers must handle LLMError and fall
back to plain text (InterviewAgent does this).

Providers: Anthropic Messages API and Google Gemini REST API. Adding another
provider (OpenAI, Groq...) means one more small subclass.
"""
import logging
from abc import ABC, abstractmethod

import httpx

from app.config import Settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Any failure talking to the model (network, timeout, bad response)."""


class LLMClient(ABC):
    @abstractmethod
    async def generate(self, system: str, messages: list[dict[str, str]], max_tokens: int = 200) -> str:
        """messages: [{"role": "user"|"assistant", "content": "..."}], ending with "user"."""


class AnthropicClient(LLMClient):
    URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: str, model: str, timeout: float = 8.0,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._api_key = api_key
        self._model = model
        self._http = httpx.AsyncClient(timeout=timeout, transport=transport)

    async def generate(self, system: str, messages: list[dict[str, str]], max_tokens: int = 200) -> str:
        payload = {"model": self._model, "max_tokens": max_tokens, "system": system, "messages": messages}
        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        try:
            response = await self._http.post(self.URL, json=payload, headers=headers)
            response.raise_for_status()
            blocks = response.json().get("content", [])
        except (httpx.HTTPError, ValueError) as error:
            raise LLMError(f"Anthropic request failed: {error}") from error
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
        if not text:
            raise LLMError("Anthropic returned no text")
        return text


class GeminiClient(LLMClient):
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, api_key: str, model: str, timeout: float = 8.0,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._api_key = api_key
        self._model = model
        self._http = httpx.AsyncClient(timeout=timeout, transport=transport)

    async def generate(self, system: str, messages: list[dict[str, str]], max_tokens: int = 200) -> str:
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ]
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": contents,
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.7},
        }
        url = f"{self.BASE_URL}/{self._model}:generateContent"
        try:
            response = await self._http.post(url, json=payload, headers={"x-goog-api-key": self._api_key})
            response.raise_for_status()
            candidates = response.json().get("candidates", [])
            parts = candidates[0]["content"]["parts"] if candidates else []
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as error:
            raise LLMError(f"Gemini request failed: {error}") from error
        text = "".join(p.get("text", "") for p in parts).strip()
        if not text:
            raise LLMError("Gemini returned no text")
        return text


def get_llm_client(settings: Settings) -> LLMClient | None:
    """Build the configured client, or None (interviewer then uses fixed questions)."""
    provider = settings.llm_provider.lower()
    if provider == "none":
        return None
    if not settings.llm_api_key or not settings.llm_model:
        logger.warning("LLM_PROVIDER=%s but LLM_API_KEY or LLM_MODEL is missing; using fixed questions", provider)
        return None
    if provider == "anthropic":
        return AnthropicClient(settings.llm_api_key, settings.llm_model, settings.llm_timeout_seconds)
    if provider == "gemini":
        return GeminiClient(settings.llm_api_key, settings.llm_model, settings.llm_timeout_seconds)
    logger.warning("Unknown LLM_PROVIDER=%s; using fixed questions", provider)
    return None
