"""The UI plan: what the LLM is asked to produce.

Data-bearing blocks carry a declarative query instead of numbers, so the model
cannot invent figures; the server hydrates each plan block into a spec block.
"""

from typing import Annotated, Literal

from pydantic import Field

from app.schemas.base import ChartType, ExploreField, ResultView, StrictModel
from app.schemas.query import MetricQuery, SalesQuery


class TextPlan(StrictModel):
    type: Literal["text"] = "text"
    title: str | None = Field(default=None, max_length=120)
    content: str = Field(min_length=1, max_length=4000)


class KpiPlan(StrictModel):
    type: Literal["kpi"] = "kpi"
    label: str = Field(min_length=1, max_length=80)
    query: MetricQuery


class ChartPlan(StrictModel):
    type: Literal["chart"] = "chart"
    title: str = Field(min_length=1, max_length=120)
    chart_type: ChartType
    query: SalesQuery


class TablePlan(StrictModel):
    type: Literal["table"] = "table"
    title: str = Field(min_length=1, max_length=120)
    query: SalesQuery
    filterable: bool = True


class FormFieldPlan(StrictModel):
    name: ExploreField
    label: str = Field(min_length=1, max_length=60)


class FormPlan(StrictModel):
    type: Literal["form"] = "form"
    title: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=400)
    fields: list[FormFieldPlan] = Field(min_length=1, max_length=5)
    submit_label: str = Field(default="Explore", min_length=1, max_length=40)
    result_view: ResultView = "chart"


PlanBlock = Annotated[
    TextPlan | KpiPlan | ChartPlan | TablePlan | FormPlan,
    Field(discriminator="type"),
]


class UiPlan(StrictModel):
    """Root object the LLM must return."""

    title: str = Field(min_length=1, max_length=120)
    blocks: list[PlanBlock] = Field(min_length=1, max_length=12)
