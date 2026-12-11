"""Adapters for HTTP chat APIs.

``HttpChatProvider`` is a Template Method: it owns the request/response cycle and
error mapping, while each subclass (an Adapter to one vendor API) only says how
to build the request and where the text is in the response.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import httpx

from app.llm.base import ChatMessage, LLMProviderError


@dataclass(frozen=True, slots=True)
class HttpRequest:
    url: str
    headers: dict[str, str]
    payload: dict[str, Any]


class HttpChatProvider(ABC):
    name: str

    def __init__(self, client: httpx.AsyncClient, model: str, temperature: float = 0.0) -> None:
        self._client = client
        self._model = model
        self._temperature = temperature

    async def complete(self, messages: Sequence[ChatMessage]) -> str:
        request = self._build_request(messages)
        try:
            response = await self._client.post(
                request.url, headers=request.headers, json=request.payload
            )
            response.raise_for_status()
            return self._extract_text(response.json())
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(
                f"{self.name} returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"{self.name} request failed: {exc}") from exc
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMProviderError(f"{self.name} returned an unexpected payload") from exc

    @abstractmethod
    def _build_request(self, messages: Sequence[ChatMessage]) -> HttpRequest: ...

    @abstractmethod
    def _extract_text(self, body: Any) -> str: ...


class OpenAICompatibleProvider(HttpChatProvider):
    """Any ``/chat/completions`` API: OpenAI, Ollama, vLLM, LM Studio, Groq..."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        model: str,
        base_url: str,
        api_key: str | None = None,
        json_mode: bool = True,
        name: str = "openai",
    ) -> None:
        super().__init__(client, model)
        self.name = name
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._json_mode = json_mode

    def _build_request(self, messages: Sequence[ChatMessage]) -> HttpRequest:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": self._temperature,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        if self._json_mode:
            payload["response_format"] = {"type": "json_object"}
        return HttpRequest(f"{self._base_url}/chat/completions", headers, payload)

    def _extract_text(self, body: Any) -> str:
        return str(body["choices"][0]["message"]["content"])


class AnthropicProvider(HttpChatProvider):
    """The Anthropic Messages API: the system prompt travels outside the message list."""

    name = "anthropic"
    API_VERSION = "2023-06-01"

    def __init__(
        self,
        client: httpx.AsyncClient,
        model: str,
        api_key: str,
        base_url: str = "https://api.anthropic.com",
        max_tokens: int = 4096,
    ) -> None:
        super().__init__(client, model)
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._max_tokens = max_tokens

    def _build_request(self, messages: Sequence[ChatMessage]) -> HttpRequest:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        payload: dict[str, Any] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "temperature": self._temperature,
            "messages": [
                {"role": m.role, "content": m.content} for m in messages if m.role != "system"
            ],
        }
        if system:
            payload["system"] = system
        headers = {"x-api-key": self._api_key, "anthropic-version": self.API_VERSION}
        return HttpRequest(f"{self._base_url}/v1/messages", headers, payload)

    def _extract_text(self, body: Any) -> str:
        return "".join(part["text"] for part in body["content"] if part["type"] == "text")
