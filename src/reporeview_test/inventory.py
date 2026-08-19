"""Inventory reservation and order placement services."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping

from .orders import Order, OrderLine


class InsufficientStockError(ValueError):
    """Raised when a reservation exceeds available inventory."""


def _required_text(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    return normalized


class Inventory:
    def __init__(self, quantities: Mapping[str, int]) -> None:
        self._quantities: dict[str, int] = {}
        for sku, quantity in quantities.items():
            normalized_sku = _required_text(sku, field_name="sku")
            if not isinstance(quantity, int) or isinstance(quantity, bool):
                raise TypeError("inventory quantity must be an integer")
            if quantity < 0:
                raise ValueError("inventory quantity must not be negative")
            if normalized_sku in self._quantities:
                raise ValueError(f"duplicate inventory sku: {normalized_sku}")
            self._quantities[normalized_sku] = quantity

    def available(self, sku: str) -> int:
        return self._quantities.get(_required_text(sku, field_name="sku"), 0)

    def reserve(self, lines: Iterable[OrderLine]) -> None:
        requested = Counter[str]()
        for line in lines:
            requested[line.sku] += line.quantity

        for sku, quantity in requested.items():
            if self.available(sku) < quantity:
                raise InsufficientStockError(f"insufficient stock for {sku}")
        for sku, quantity in requested.items():
            self._quantities[sku] -= quantity

    def release(self, lines: Iterable[OrderLine]) -> None:
        for line in lines:
            self._quantities[line.sku] = self.available(line.sku) + line.quantity


OrderFactory = Callable[[str, str, list[OrderLine]], Order]


class OrderPlacementService:
    def __init__(
        self,
        inventory: Inventory,
        *,
        order_factory: OrderFactory | None = None,
    ) -> None:
        self._inventory = inventory
        self._order_factory = order_factory or (
            lambda order_id, tenant_id, lines: Order(order_id, tenant_id, lines)
        )
        self._orders: dict[str, Order] = {}

    def place_order(
        self,
        order_id: str,
        tenant_id: str,
        lines: Iterable[OrderLine],
    ) -> Order:
        normalized_order_id = _required_text(order_id, field_name="order id")
        normalized_tenant_id = _required_text(tenant_id, field_name="tenant id")
        order_lines = list(lines)
        if not order_lines:
            raise ValueError("order must contain at least one line")
        if normalized_order_id in self._orders:
            raise ValueError(f"order already exists: {normalized_order_id}")

        self._inventory.reserve(order_lines)
        order = self._order_factory(
            normalized_order_id, normalized_tenant_id, order_lines
        )
        self._orders[normalized_order_id] = order
        return order

    def get_order(self, order_id: str) -> Order | None:
        return self._orders.get(_required_text(order_id, field_name="order id"))
