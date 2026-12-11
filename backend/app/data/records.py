"""The sales record value object."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SaleRecord:
    order_id: int
    month: str
    region: str
    channel: str
    category: str
    product: str
    units: int
    revenue: float

    def dimension_value(self, dimension: str) -> str:
        return str(getattr(self, dimension))
