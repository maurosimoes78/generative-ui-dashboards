"""Repository pattern: read-only access to sales records and their vocabulary."""

from collections.abc import Sequence
from typing import Protocol

from app.data.dataset import CHANNELS, MONTHS, PRODUCTS, REGIONS, generate_sales
from app.data.records import SaleRecord
from app.schemas.base import Dimension


class SalesRepository(Protocol):
    """Read-only port. Adapters may load from memory, CSV or a database."""

    def records(self) -> Sequence[SaleRecord]: ...

    def vocabulary(self, dimension: Dimension) -> list[str]:
        """Known values of a dimension, in their natural display order."""
        ...


class InMemorySalesRepository:
    """Adapter over the deterministic sample dataset."""

    def __init__(self, records: Sequence[SaleRecord] | None = None) -> None:
        self._records = tuple(records if records is not None else generate_sales())
        self._vocabulary: dict[str, list[str]] = {
            "month": list(MONTHS),
            "region": list(REGIONS),
            "channel": list(CHANNELS),
            "category": list(dict.fromkeys(product.category for product in PRODUCTS)),
            "product": [product.name for product in PRODUCTS],
        }

    def records(self) -> Sequence[SaleRecord]:
        return self._records

    def vocabulary(self, dimension: Dimension) -> list[str]:
        return list(self._vocabulary[dimension])
