"""Metric catalog: one Strategy object per metric, looked up in a Registry."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from app.data.records import SaleRecord
from app.schemas.base import Dimension, Metric, ValueFormat

Aggregator = Callable[[Sequence[SaleRecord]], float]


def _revenue(records: Sequence[SaleRecord]) -> float:
    return round(sum(record.revenue for record in records), 2)


def _units(records: Sequence[SaleRecord]) -> float:
    return float(sum(record.units for record in records))


def _orders(records: Sequence[SaleRecord]) -> float:
    return float(len(records))


def _average_order_value(records: Sequence[SaleRecord]) -> float:
    return round(_revenue(records) / len(records), 2) if records else 0.0


@dataclass(frozen=True, slots=True)
class MetricDefinition:
    """Strategy: how a metric is aggregated, labelled and formatted."""

    key: Metric
    label: str
    format: ValueFormat
    aggregate: Aggregator


METRICS: Mapping[Metric, MetricDefinition] = {
    definition.key: definition
    for definition in (
        MetricDefinition("revenue", "Revenue", "currency", _revenue),
        MetricDefinition("units", "Units sold", "number", _units),
        MetricDefinition("orders", "Orders", "number", _orders),
        MetricDefinition(
            "average_order_value", "Average order value", "currency", _average_order_value
        ),
    )
}

DIMENSION_LABELS: Mapping[Dimension, str] = {
    "month": "Month",
    "region": "Region",
    "category": "Category",
    "product": "Product",
    "channel": "Channel",
}
