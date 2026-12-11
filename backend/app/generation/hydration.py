"""Hydration: turns plan blocks (queries) into spec blocks (data).

Each block type has its own Strategy (``BlockHydrator``); ``PlanHydrator`` keeps
them in a Registry keyed by the discriminator, so a new block type is added by
registering one class, without touching the others (Open/Closed).
"""

from collections.abc import Mapping
from typing import Protocol

from app.data.engine import QueryEngine
from app.data.metrics import DIMENSION_LABELS, METRICS
from app.schemas.base import ALL, ExploreField
from app.schemas.plan import ChartPlan, FormPlan, KpiPlan, PlanBlock, TablePlan, TextPlan, UiPlan
from app.schemas.spec import (
    ChartBlock,
    ChartPoint,
    FormBlock,
    FormField,
    KpiBlock,
    SelectOption,
    TableBlock,
    TableColumn,
    TextBlock,
    UiBlock,
    UiSpec,
)


class BlockHydrator(Protocol):
    """Strategy: hydrates one kind of plan block."""

    def hydrate(self, block: PlanBlock, engine: QueryEngine) -> UiBlock: ...


class TextHydrator:
    def hydrate(self, block: TextPlan, engine: QueryEngine) -> UiBlock:
        return TextBlock(title=block.title, content=block.content)


class KpiHydrator:
    def hydrate(self, block: KpiPlan, engine: QueryEngine) -> UiBlock:
        metric = METRICS[block.query.metric]
        return KpiBlock(label=block.label, value=engine.total(block.query), format=metric.format)


class ChartHydrator:
    def hydrate(self, block: ChartPlan, engine: QueryEngine) -> UiBlock:
        metric = METRICS[block.query.metric]
        return ChartBlock(
            title=block.title,
            chart_type=block.chart_type,
            x_label=DIMENSION_LABELS[block.query.group_by],
            y_label=metric.label,
            format=metric.format,
            points=[ChartPoint(label=label, value=value) for label, value in
                    engine.aggregate(block.query)],
        )


class TableHydrator:
    """A table lists every metric per group, sorted by the metric the plan asked for."""

    def hydrate(self, block: TablePlan, engine: QueryEngine) -> UiBlock:
        dimension = block.query.group_by
        columns = [TableColumn(key=dimension, label=DIMENSION_LABELS[dimension])]
        columns += [
            TableColumn(key=m.key, label=m.label, format=m.format) for m in METRICS.values()
        ]
        rows: list[dict[str, str | float]] = [
            {dimension: group.label}
            | {m.key: m.aggregate(group.records) for m in METRICS.values()}
            for group in engine.groups(block.query)
        ]
        return TableBlock(
            title=block.title, columns=columns, rows=rows, filterable=block.filterable
        )


class FormHydrator:
    """Fills each form field with the options the data layer actually accepts."""

    def hydrate(self, block: FormPlan, engine: QueryEngine) -> UiBlock:
        return FormBlock(
            title=block.title,
            description=block.description,
            fields=[
                FormField(name=f.name, label=f.label, options=self._options(f.name, engine),
                          default=self._default(f.name))
                for f in block.fields
            ],
            submit_label=block.submit_label,
            result_view=block.result_view,
        )

    @staticmethod
    def _options(name: ExploreField, engine: QueryEngine) -> list[SelectOption]:
        if name == "metric":
            return [SelectOption(value=m.key, label=m.label) for m in METRICS.values()]
        if name == "group_by":
            return [SelectOption(value=k, label=v) for k, v in DIMENSION_LABELS.items()]
        return [SelectOption(value=ALL, label="All")] + [
            SelectOption(value=value, label=value) for value in engine.vocabulary(name)
        ]

    @staticmethod
    def _default(name: ExploreField) -> str:
        return {"metric": "revenue", "group_by": "month"}.get(name, ALL)


DEFAULT_HYDRATORS: Mapping[str, BlockHydrator] = {
    "text": TextHydrator(),
    "kpi": KpiHydrator(),
    "chart": ChartHydrator(),
    "table": TableHydrator(),
    "form": FormHydrator(),
}


class PlanHydrator:
    """Registry of block hydrators; turns a whole plan into a spec."""

    def __init__(
        self, engine: QueryEngine, hydrators: Mapping[str, BlockHydrator] = DEFAULT_HYDRATORS
    ) -> None:
        self._engine = engine
        self._hydrators = dict(hydrators)

    def hydrate(self, plan: UiPlan) -> UiSpec:
        return UiSpec(
            title=plan.title,
            blocks=[self._hydrators[block.type].hydrate(block, self._engine)
                    for block in plan.blocks],
        )
