import pytest
from pydantic import ValidationError

from app.data.dataset import generate_sales
from app.data.engine import QueryEngine, QueryError
from app.data.metrics import METRICS
from app.data.records import SaleRecord
from app.data.repository import InMemorySalesRepository
from app.schemas.query import Filter, MetricQuery, SalesQuery


def _record(order_id: int, region: str, month: str, revenue: float, units: int) -> SaleRecord:
    return SaleRecord(order_id, month, region, "Online", "Audio", "Bluetooth Speaker", units,
                      revenue)


@pytest.fixture
def small_engine() -> QueryEngine:
    records = [
        _record(1, "North", "2025-01", 100.0, 1),
        _record(2, "North", "2025-02", 300.0, 3),
        _record(3, "South", "2025-01", 50.0, 2),
    ]
    return QueryEngine(InMemorySalesRepository(records))


def test_dataset_is_deterministic() -> None:
    assert generate_sales() == generate_sales()
    assert generate_sales(seed=1) != generate_sales(seed=2)


def test_total_applies_filters(small_engine: QueryEngine) -> None:
    query = MetricQuery(metric="revenue", filters=[Filter(dimension="region", values=["North"])])
    assert small_engine.total(query) == 400.0


@pytest.mark.parametrize(
    ("metric", "expected"),
    [("revenue", 450.0), ("units", 6.0), ("orders", 3.0), ("average_order_value", 150.0)],
)
def test_metric_strategies(small_engine: QueryEngine, metric: str, expected: float) -> None:
    assert small_engine.total(MetricQuery(metric=metric)) == expected


def test_average_order_value_of_nothing_is_zero() -> None:
    assert METRICS["average_order_value"].aggregate([]) == 0.0


def test_aggregate_keeps_natural_order_by_default(small_engine: QueryEngine) -> None:
    query = SalesQuery(metric="revenue", group_by="month")
    assert small_engine.aggregate(query) == [("2025-01", 150.0), ("2025-02", 300.0)]


def test_aggregate_sorts_and_limits(small_engine: QueryEngine) -> None:
    query = SalesQuery(metric="units", group_by="region", sort="asc", limit=1)
    assert small_engine.aggregate(query) == [("South", 2.0)]


def test_unknown_filter_value_is_rejected(small_engine: QueryEngine) -> None:
    query = MetricQuery(metric="revenue", filters=[Filter(dimension="region", values=["Mars"])])
    with pytest.raises(QueryError, match="Mars"):
        small_engine.total(query)


@pytest.mark.parametrize(
    "payload",
    [
        {"metric": "profit", "group_by": "month"},
        {"metric": "revenue", "group_by": "customer"},
        {"metric": "revenue", "group_by": "month", "limit": 500},
        {"metric": "revenue", "group_by": "month", "sql": "DROP TABLE sales"},
    ],
)
def test_query_model_rejects_anything_outside_the_vocabulary(payload: dict) -> None:
    with pytest.raises(ValidationError):
        SalesQuery.model_validate(payload)


def test_full_dataset_totals_are_consistent(engine: QueryEngine) -> None:
    by_region = engine.aggregate(SalesQuery(metric="revenue", group_by="region"))
    assert sum(value for _, value in by_region) == pytest.approx(
        engine.total(MetricQuery(metric="revenue"))
    )
