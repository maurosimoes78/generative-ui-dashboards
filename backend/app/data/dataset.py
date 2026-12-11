"""Deterministic sample dataset: one year of orders for a small electronics store.

The data is generated from a fixed seed so the demo and the tests always show the
same numbers.
"""

import random
from dataclasses import dataclass

from app.data.records import SaleRecord

MONTHS = [f"2025-{month:02d}" for month in range(1, 13)]
REGIONS = ["North", "South", "East", "West"]
CHANNELS = ["Online", "Retail", "Partner"]


@dataclass(frozen=True, slots=True)
class Product:
    name: str
    category: str
    unit_price: float


PRODUCTS = [
    Product("Laptop Pro", "Computers", 1450.0),
    Product("Laptop Air", "Computers", 990.0),
    Product("Desktop Tower", "Computers", 1200.0),
    Product("4K Monitor", "Peripherals", 380.0),
    Product("Mechanical Keyboard", "Peripherals", 120.0),
    Product("Wireless Mouse", "Peripherals", 45.0),
    Product("Noise-Cancelling Headset", "Audio", 210.0),
    Product("Bluetooth Speaker", "Audio", 95.0),
    Product("Smartphone X", "Mobile", 870.0),
    Product("Tablet 11", "Mobile", 560.0),
]

# Seasonal demand multiplier per month (back-to-school and holiday peaks).
_SEASONALITY = [0.8, 0.75, 0.9, 0.95, 1.0, 1.05, 1.1, 1.3, 1.15, 1.05, 1.45, 1.7]
_REGION_WEIGHTS = [1.2, 0.85, 1.0, 1.1]
_CHANNEL_WEIGHTS = [0.5, 0.35, 0.15]
_DISCOUNTS = [0.0, 0.0, 0.05, 0.1]


def generate_sales(seed: int = 42, orders_per_month: int = 110) -> list[SaleRecord]:
    rng = random.Random(seed)
    records: list[SaleRecord] = []
    for month, season in zip(MONTHS, _SEASONALITY, strict=True):
        for _ in range(round(orders_per_month * season)):
            product = rng.choice(PRODUCTS)
            units = rng.randint(1, 4)
            discount = rng.choice(_DISCOUNTS)
            records.append(
                SaleRecord(
                    order_id=len(records) + 1,
                    month=month,
                    region=rng.choices(REGIONS, weights=_REGION_WEIGHTS)[0],
                    channel=rng.choices(CHANNELS, weights=_CHANNEL_WEIGHTS)[0],
                    category=product.category,
                    product=product.name,
                    units=units,
                    revenue=round(units * product.unit_price * (1.0 - discount), 2),
                )
            )
    return records
