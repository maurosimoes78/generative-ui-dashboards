"""Shared base model and vocabulary types."""

from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    """Base for every contract model: unknown keys are rejected, never silently dropped."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        # Responses always carry every field, so generated client types need no `?`.
        json_schema_serialization_defaults_required=True,
    )


Metric = Literal["revenue", "units", "orders", "average_order_value"]
Dimension = Literal["month", "region", "category", "product", "channel"]
FilterDimension = Literal["region", "category", "product", "channel"]
FILTER_DIMENSIONS: tuple[FilterDimension, ...] = get_args(FilterDimension)
ValueFormat = Literal["currency", "number", "percent"]
ChartType = Literal["bar", "line", "pie"]
ResultView = Literal["chart", "table"]
ALL = "all"
"""Form value meaning \"no filter on this dimension\"."""

ExploreField = Literal["metric", "group_by", "region", "category", "channel"]
