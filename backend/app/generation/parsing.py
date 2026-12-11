"""Parsing and repairing raw LLM output into a validated ``UiPlan``.

LLMs often wrap JSON in prose or Markdown fences, leave trailing commas, or return
the block list without the root object. Cheap, deterministic repairs fix those
cases locally; anything else becomes a precise error message that the generation
service sends back to the model for a retry.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from pydantic import ValidationError

from app.schemas.plan import UiPlan


class TextRepair(Protocol):
    """Strategy: one textual fix applied before JSON decoding."""

    def apply(self, text: str) -> str: ...


class StripCodeFences:
    _FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)

    def apply(self, text: str) -> str:
        match = self._FENCE.search(text)
        return match.group(1) if match else text


class ExtractOutermostObject:
    """Drops prose before the first brace (or bracket) and after the matching last one."""

    def apply(self, text: str) -> str:
        starts = [i for i in (text.find("{"), text.find("[")) if i >= 0]
        if not starts:
            return text
        start = min(starts)
        end = text.rfind("}" if text[start] == "{" else "]")
        return text[start : end + 1] if end > start else text


class RemoveTrailingCommas:
    _TRAILING = re.compile(r",\s*([}\]])")

    def apply(self, text: str) -> str:
        return self._TRAILING.sub(r"\1", text)


class CompositeRepair:
    """Composite: a sequence of repairs that behaves like a single repair."""

    def __init__(self, repairs: Sequence[TextRepair]) -> None:
        self._repairs = tuple(repairs)

    def apply(self, text: str) -> str:
        for repair in self._repairs:
            text = repair.apply(text)
        return text


DEFAULT_REPAIR = CompositeRepair([StripCodeFences(), ExtractOutermostObject(),
                                  RemoveTrailingCommas()])


@dataclass(frozen=True, slots=True)
class ParseOutcome:
    plan: UiPlan | None
    repaired: bool
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.plan is not None


class PlanParser:
    def __init__(self, repair: TextRepair = DEFAULT_REPAIR) -> None:
        self._repair = repair

    def parse(self, raw: str) -> ParseOutcome:
        data, repaired = self._decode(raw)
        if data is None:
            return ParseOutcome(None, repaired, "The response is not valid JSON.")
        if isinstance(data, list):
            data, repaired = {"title": "Dashboard", "blocks": data}, True
        try:
            return ParseOutcome(UiPlan.model_validate(data), repaired)
        except ValidationError as exc:
            return ParseOutcome(None, repaired, format_validation_error(exc))

    def _decode(self, raw: str) -> tuple[Any, bool]:
        try:
            return json.loads(raw), False
        except json.JSONDecodeError:
            pass
        try:
            return json.loads(self._repair.apply(raw)), True
        except json.JSONDecodeError:
            return None, True


def format_validation_error(exc: ValidationError, limit: int = 8) -> str:
    """Compact, model-friendly description of what is wrong and where."""
    lines = [
        f"- {'.'.join(str(part) for part in error['loc']) or '<root>'}: {error['msg']}"
        for error in exc.errors()[:limit]
    ]
    return "The JSON does not match the schema:\n" + "\n".join(lines)
