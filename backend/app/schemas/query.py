"""Declarative query models: the only way the LLM can ask for data.

The LLM never writes SQL or code. It fills in these models, which are validated by
Pydantic (closed vocabularies, bounded limits) before the query engine runs them.
"""

from typing import Literal

from pydantic import Field

from app.schemas.base import Dimension, FilterDimension, Metric, StrictModel


class Filter(StrictModel):
    """Keep only records whose dimension takes one of the given values."""

    dimension: FilterDimension
    values: list[str] = Field(min_length=1, max_length=20)


class MetricQuery(StrictModel):
    """A single aggregated number, such as total revenue in the North region."""

    metric: Metric
    filters: list[Filter] = Field(default_factory=list, max_length=4)


class SalesQuery(MetricQuery):
    """A metric aggregated per value of one dimension."""

    group_by: Dimension
    sort: Literal["natural", "asc", "desc"] = "natural"
    limit: int = Field(default=12, ge=1, le=50)
