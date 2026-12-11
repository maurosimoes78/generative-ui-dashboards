"""The UI spec: the hydrated, render-ready structure sent to the frontend.

This module is exported to JSON Schema and to the TypeScript/Zod contract used by
the React app (see ``app.codegen``).
"""

from typing import Annotated, Literal

from pydantic import Field

from app.schemas.base import ChartType, ExploreField, ResultView, StrictModel, ValueFormat


class TextBlock(StrictModel):
    type: Literal["text"] = "text"
    title: str | None = None
    content: str


class KpiBlock(StrictModel):
    type: Literal["kpi"] = "kpi"
    label: str
    value: float
    format: ValueFormat


class ChartPoint(StrictModel):
    label: str
    value: float


class ChartBlock(StrictModel):
    type: Literal["chart"] = "chart"
    title: str
    chart_type: ChartType
    x_label: str
    y_label: str
    format: ValueFormat
    points: list[ChartPoint]


class TableColumn(StrictModel):
    key: str
    label: str
    format: ValueFormat | None = None


class TableBlock(StrictModel):
    type: Literal["table"] = "table"
    title: str
    columns: list[TableColumn] = Field(min_length=1)
    rows: list[dict[str, str | float]]
    filterable: bool


class SelectOption(StrictModel):
    value: str
    label: str


class FormField(StrictModel):
    name: ExploreField
    label: str
    options: list[SelectOption] = Field(min_length=1)
    default: str


class FormBlock(StrictModel):
    type: Literal["form"] = "form"
    title: str
    description: str | None = None
    fields: list[FormField] = Field(min_length=1)
    submit_label: str
    result_view: ResultView


UiBlock = Annotated[
    TextBlock | KpiBlock | ChartBlock | TableBlock | FormBlock,
    Field(discriminator="type"),
]


class UiSpec(StrictModel):
    title: str
    blocks: list[UiBlock] = Field(min_length=1)
