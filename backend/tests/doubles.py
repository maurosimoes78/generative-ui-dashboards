"""Test doubles shared by the test modules."""

from collections.abc import Sequence

from app.llm.base import ChatMessage


class ScriptedProvider:
    """Test double: replays canned answers and records every conversation it sees."""

    name = "scripted"

    def __init__(self, *answers: str | Exception) -> None:
        self._answers = list(answers)
        self.calls: list[list[ChatMessage]] = []

    async def complete(self, messages: Sequence[ChatMessage]) -> str:
        self.calls.append(list(messages))
        answer = self._answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer
