"""A deterministic, keyword-driven provider for demos and tests without an API key.

It reads only the last user message and walks a Chain of Responsibility of intent
rules; the first rule that recognises the question builds the plan. The answer is
the plan serialised as JSON, exactly what a real model is asked to return.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol

from app.llm.base import ChatMessage
from app.schemas.base import FilterDimension, Metric
from app.schemas.plan import (
    ChartPlan,
    FormFieldPlan,
    FormPlan,
    KpiPlan,
    PlanBlock,
    TablePlan,
    TextPlan,
    UiPlan,
)
from app.schemas.query import Filter, MetricQuery, SalesQuery

Vocabulary = Mapping[FilterDimension, Sequence[str]]

_METRIC_KEYWORDS: tuple[tuple[Metric, tuple[str, ...]], ...] = (
    ("average_order_value", ("average order", "aov", "basket", "ticket")),
    ("units", ("unit", "quantity", "volume")),
    ("orders", ("order", "transaction")),
)


@dataclass(frozen=True)
class Question:
    """The parsed question shared by every rule."""

    text: str
    metric: Metric
    filters: list[Filter] = field(default_factory=list)

    def mentions(self, *keywords: str) -> bool:
        return any(keyword in self.text for keyword in keywords)

    def number(self, default: int) -> int:
        match = re.search(r"\b(?:top|best|worst)\s+(\d{1,2})\b", self.text)
        return int(match.group(1)) if match else default

    def scope(self) -> str:
        if not self.filters:
            return ""
        return " (" + ", ".join(", ".join(f.values) for f in self.filters) + ")"


class IntentRule(Protocol):
    """Handler in the Chain of Responsibility: returns a plan or passes (None)."""

    def build(self, question: Question) -> UiPlan | None: ...


def _query(question: Question, group_by: str, **extra: object) -> SalesQuery:
    return SalesQuery.model_validate(
        {"metric": question.metric, "group_by": group_by, "filters": question.filters, **extra}
    )


def _metric_name(question: Question) -> str:
    return question.metric.replace("_", " ")


class ExploreRule:
    def build(self, question: Question) -> UiPlan | None:
        if not question.mentions("explore", "filter", "form", "custom", "slice"):
            return None
        fields = [
            FormFieldPlan(name="metric", label="Metric"),
            FormFieldPlan(name="group_by", label="Group by"),
            FormFieldPlan(name="region", label="Region"),
            FormFieldPlan(name="channel", label="Channel"),
            FormFieldPlan(name="category", label="Category"),
        ]
        view = "table" if question.mentions("table") else "chart"
        return UiPlan(
            title="Explore sales",
            blocks=[
                TextPlan(content="Pick a metric, a grouping and optional filters."),
                FormPlan(title="Build your own view", fields=fields, result_view=view),
            ],
        )


class TrendRule:
    def build(self, question: Question) -> UiPlan | None:
        if not question.mentions("trend", "over time", "monthly", "by month", "evolution",
                                 "season"):
            return None
        name = _metric_name(question)
        return UiPlan(
            title=f"Monthly {name}{question.scope()}",
            blocks=[
                KpiPlan(label=f"Total {name}",
                        query=MetricQuery(metric=question.metric, filters=question.filters)),
                ChartPlan(title=f"{name.capitalize()} per month", chart_type="line",
                          query=_query(question, "month")),
                TextPlan(content="Each point aggregates every order placed in that month."),
            ],
        )


class ShareRule:
    def build(self, question: Question) -> UiPlan | None:
        if not question.mentions("share", "split", "mix", "breakdown", "proportion"):
            return None
        group_by = next(
            (dim for dim in ("region", "category", "product") if question.mentions(dim)),
            "channel",
        )
        return UiPlan(
            title=f"{_metric_name(question).capitalize()} share by {group_by}",
            blocks=[ChartPlan(title=f"Share by {group_by}{question.scope()}", chart_type="pie",
                              query=_query(question, group_by, sort="desc", limit=8))],
        )


class RankingRule:
    def build(self, question: Question) -> UiPlan | None:
        if not question.mentions("top", "best", "worst", "ranking", "rank", "by product"):
            return None
        group_by = "region" if question.mentions("region") else "product"
        sort = "asc" if question.mentions("worst") else "desc"
        limit = question.number(default=5)
        return UiPlan(
            title=f"Top {group_by}s by {_metric_name(question)}",
            blocks=[ChartPlan(title=f"{_metric_name(question).capitalize()} by {group_by}"
                                    f"{question.scope()}",
                              chart_type="bar",
                              query=_query(question, group_by, sort=sort, limit=limit))],
        )


class TableRule:
    def build(self, question: Question) -> UiPlan | None:
        if not question.mentions("table", "list", "detail"):
            return None
        group_by = next(
            (dim for dim in ("region", "category", "channel", "month") if question.mentions(dim)),
            "product",
        )
        return UiPlan(
            title=f"Sales by {group_by}",
            blocks=[TablePlan(title=f"Sales by {group_by}{question.scope()}",
                              query=_query(question, group_by, sort="desc", limit=50))],
        )


class OverviewRule:
    """Default handler at the end of the chain: always answers."""

    def build(self, question: Question) -> UiPlan | None:
        filters = question.filters
        kpis: list[PlanBlock] = [
            KpiPlan(label=label, query=MetricQuery(metric=metric, filters=filters))
            for metric, label in (("revenue", "Revenue"), ("orders", "Orders"),
                                  ("units", "Units sold"),
                                  ("average_order_value", "Average order value"))
        ]
        return UiPlan(
            title=f"Sales overview{question.scope()}",
            blocks=[
                *kpis,
                ChartPlan(title="Revenue per month", chart_type="line",
                          query=SalesQuery(metric="revenue", group_by="month", filters=filters)),
                ChartPlan(title="Revenue by region", chart_type="bar",
                          query=SalesQuery(metric="revenue", group_by="region", filters=filters,
                                           sort="desc")),
                TextPlan(content="Ask for trends, rankings, shares, tables, or say 'explore' "
                                 "to build your own view."),
            ],
        )


DEFAULT_RULES: tuple[IntentRule, ...] = (
    ExploreRule(), TableRule(), TrendRule(), ShareRule(), RankingRule(), OverviewRule(),
)


class FakeLLMProvider:
    name = "fake"

    def __init__(self, vocabulary: Vocabulary,
                 rules: Sequence[IntentRule] = DEFAULT_RULES) -> None:
        self._vocabulary = vocabulary
        self._rules = tuple(rules)

    async def complete(self, messages: Sequence[ChatMessage]) -> str:
        text = next((m.content for m in reversed(messages) if m.role == "user"), "")
        question = self._parse(text)
        plan = next(plan for rule in self._rules if (plan := rule.build(question)) is not None)
        return plan.model_dump_json(exclude_defaults=False)

    def _parse(self, text: str) -> Question:
        lowered = text.lower()
        metric = next(
            (key for key, words in _METRIC_KEYWORDS if any(word in lowered for word in words)),
            "revenue",
        )
        filters = [
            Filter(dimension=dimension, values=matches)
            for dimension, values in self._vocabulary.items()
            if (matches := [v for v in values
                            if re.search(rf"\b{re.escape(v.lower())}\b", lowered)])
        ]
        return Question(text=lowered, metric=metric, filters=filters)
