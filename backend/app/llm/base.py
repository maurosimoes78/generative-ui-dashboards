"""The LLM provider port (Strategy): every backend answers a chat with plain text."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True, slots=True)
class ChatMessage:
    role: Role
    content: str


class LLMProviderError(RuntimeError):
    """The provider could not produce a completion (network, auth, quota...)."""


class LLMProvider(Protocol):
    name: str

    async def complete(self, messages: Sequence[ChatMessage]) -> str: ...
