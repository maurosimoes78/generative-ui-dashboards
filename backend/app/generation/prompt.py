"""Builds the conversation sent to the LLM, including the plan JSON Schema."""

import json
from collections.abc import Sequence

from app.data.engine import QueryEngine
from app.llm.base import ChatMessage
from app.schemas.plan import UiPlan

_FILTER_DIMENSIONS = ("region", "category", "product", "channel")

_INSTRUCTIONS = """\
You are a dashboard designer for a sales analytics app. Answer the user's question
by returning ONE JSON object that validates against the JSON Schema below. Do not
add prose or Markdown around it.

Rules:
- Never write numbers yourself: KPI, chart and table blocks carry a `query` and the
  server computes the data.
- Prefer a line chart grouped by month for trends, a bar chart for rankings and a
  pie chart for shares of a whole (at most 8 slices).
- Use a `form` block when the user wants to explore or filter interactively.
- Use a short `text` block to explain what the dashboard shows.
- Filter values must be taken from the known values listed below.
"""


class PromptBuilder:
    def __init__(self, engine: QueryEngine) -> None:
        self._system = self._build_system_prompt(engine)

    @property
    def system_prompt(self) -> str:
        return self._system

    def initial(self, question: str) -> list[ChatMessage]:
        return [ChatMessage("system", self._system), ChatMessage("user", question)]

    def correction(
        self, history: Sequence[ChatMessage], raw_answer: str, error: str
    ) -> list[ChatMessage]:
        return [
            *history,
            ChatMessage("assistant", raw_answer),
            ChatMessage(
                "user",
                f"{error}\nReturn the corrected JSON object only, following the schema.",
            ),
        ]

    @staticmethod
    def _build_system_prompt(engine: QueryEngine) -> str:
        schema = json.dumps(UiPlan.model_json_schema(), separators=(",", ":"))
        vocabulary = "\n".join(
            f"- {dimension}: {', '.join(engine.vocabulary(dimension))}"
            for dimension in _FILTER_DIMENSIONS
        )
        return f"{_INSTRUCTIONS}\nKnown values:\n{vocabulary}\n\nJSON Schema:\n{schema}"
