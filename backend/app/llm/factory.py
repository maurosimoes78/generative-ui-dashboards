"""Factory Method: picks and builds the LLM provider from the environment."""

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import httpx

from app.llm.base import LLMProvider
from app.llm.fake import FakeLLMProvider, Vocabulary
from app.llm.http import AnthropicProvider, OpenAICompatibleProvider


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class LLMSettings:
    provider: str = "fake"
    model: str | None = None
    api_key: str | None = None
    base_url: str | None = None
    timeout_s: float = 60.0

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "LLMSettings":
        return cls(
            provider=env.get("LLM_PROVIDER", "fake").strip().lower(),
            model=env.get("LLM_MODEL") or None,
            api_key=env.get("LLM_API_KEY") or None,
            base_url=env.get("LLM_BASE_URL") or None,
            timeout_s=float(env.get("LLM_TIMEOUT_S", "60")),
        )


Builder = Callable[[LLMSettings, Vocabulary], LLMProvider]


def _client(settings: LLMSettings) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=settings.timeout_s)


def _require_key(settings: LLMSettings) -> str:
    if not settings.api_key:
        raise ConfigurationError(f"LLM_API_KEY is required for provider '{settings.provider}'.")
    return settings.api_key


def _fake(settings: LLMSettings, vocabulary: Vocabulary) -> LLMProvider:
    return FakeLLMProvider(vocabulary)


def _openai(settings: LLMSettings, vocabulary: Vocabulary) -> LLMProvider:
    return OpenAICompatibleProvider(
        _client(settings),
        model=settings.model or "gpt-4o-mini",
        base_url=settings.base_url or "https://api.openai.com/v1",
        api_key=_require_key(settings),
    )


def _ollama(settings: LLMSettings, vocabulary: Vocabulary) -> LLMProvider:
    return OpenAICompatibleProvider(
        _client(settings),
        model=settings.model or "llama3.1",
        base_url=settings.base_url or "http://localhost:11434/v1",
        api_key=settings.api_key,
        name="ollama",
    )


def _anthropic(settings: LLMSettings, vocabulary: Vocabulary) -> LLMProvider:
    return AnthropicProvider(
        _client(settings),
        model=settings.model or "claude-sonnet-5-5",
        api_key=_require_key(settings),
        base_url=settings.base_url or "https://api.anthropic.com",
    )


BUILDERS: Mapping[str, Builder] = {
    "fake": _fake,
    "openai": _openai,
    "ollama": _ollama,
    "anthropic": _anthropic,
}


def create_provider(settings: LLMSettings, vocabulary: Vocabulary) -> LLMProvider:
    try:
        builder = BUILDERS[settings.provider]
    except KeyError:
        raise ConfigurationError(
            f"Unknown LLM_PROVIDER '{settings.provider}'; choose one of {sorted(BUILDERS)}."
        ) from None
    return builder(settings, vocabulary)
