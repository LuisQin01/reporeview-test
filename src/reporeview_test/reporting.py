"""Read models for presenting order information."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Protocol

from .orders import Order


class UserDirectory(Protocol):
    """Lookup interface for customer display information."""

    def get_display_name(self, tenant_id: str, user_id: str) -> str | None: ...


@dataclass(frozen=True, slots=True)
class OrderListItem:
    order_id: str
    total: Decimal
    customer_name: str | None


def build_order_list(
    orders: Iterable[Order], users: UserDirectory
) -> list[OrderListItem]:
    """Build order list entries enriched with customer display names."""
    items: list[OrderListItem] = []
    for order in orders:
        customer_name = (
            users.get_display_name(order.tenant_id, order.customer_id)
            if order.customer_id is not None
            else None
        )
        items.append(OrderListItem(order.order_id, order.total, customer_name))
    return items
