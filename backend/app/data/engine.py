"""Query engine: executes validated declarative queries against a repository.

No string is ever interpreted as code. Filter values are checked against the
repository vocabulary, so an unknown value is a clear error (fed back to the LLM)
instead of an empty result the model could misreport.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass

from app.data.metrics import METRICS
from app.data.records import SaleRecord
from app.data.repository import SalesRepository
from app.schemas.base import Dimension
from app.schemas.query import Filter, MetricQuery, SalesQuery


class QueryError(ValueError):
    """A query is well-formed but refers to data that does not exist."""


@dataclass(frozen=True, slots=True)
class Group:
    label: str
    records: tuple[SaleRecord, ...]


class QueryEngine:
    def __init__(self, repository: SalesRepository) -> None:
        self._repository = repository

    def vocabulary(self, dimension: Dimension) -> list[str]:
        return self._repository.vocabulary(dimension)

    def total(self, query: MetricQuery) -> float:
        return METRICS[query.metric].aggregate(self._filtered(query.filters))

    def aggregate(self, query: SalesQuery) -> list[tuple[str, float]]:
        aggregate = METRICS[query.metric].aggregate
        return [(group.label, aggregate(group.records)) for group in self.groups(query)]

    def groups(self, query: SalesQuery) -> list[Group]:
        """Records bucketed by the query dimension, sorted and limited."""
        buckets: dict[str, list[SaleRecord]] = defaultdict(list)
        for record in self._filtered(query.filters):
            buckets[record.dimension_value(query.group_by)].append(record)
        order = self._repository.vocabulary(query.group_by)
        groups = [Group(label, tuple(buckets[label])) for label in order if label in buckets]
        if query.sort != "natural":
            aggregate = METRICS[query.metric].aggregate
            groups.sort(key=lambda group: aggregate(group.records), reverse=query.sort == "desc")
        return groups[: query.limit]

    def _filtered(self, filters: Sequence[Filter]) -> list[SaleRecord]:
        for item in filters:
            self._check_values(item)
        return [
            record
            for record in self._repository.records()
            if all(record.dimension_value(f.dimension) in f.values for f in filters)
        ]

    def _check_values(self, item: Filter) -> None:
        known = self._repository.vocabulary(item.dimension)
        unknown = [value for value in item.values if value not in known]
        if unknown:
            raise QueryError(
                f"Unknown {item.dimension} value(s) {unknown}; expected one of {known}."
            )
