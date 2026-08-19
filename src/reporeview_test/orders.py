"""Order state, money, and discount calculations."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum

from .order_validation import (
    normalize_coupon_code,
    normalize_money,
    normalize_non_negative_money,
    normalize_percentage,
    normalize_required_text,
    validate_positive_quantity,
)


class OrderStatus(StrEnum):
    DRAFT = "draft"
    CONFIRMED = "confirmed"
    PAID = "paid"
    CANCELLED = "cancelled"


_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.DRAFT: frozenset({OrderStatus.CONFIRMED, OrderStatus.CANCELLED}),
    OrderStatus.CONFIRMED: frozenset({OrderStatus.PAID, OrderStatus.CANCELLED}),
    OrderStatus.PAID: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    unit_price: Decimal
    quantity: int = 1

    def __post_init__(self) -> None:
        sku = normalize_required_text(self.sku, "sku")
        validate_positive_quantity(self.quantity)
        price = normalize_non_negative_money(self.unit_price, "unit price")
        object.__setattr__(self, "sku", sku)
        object.__setattr__(self, "unit_price", price)

    @property
    def subtotal(self) -> Decimal:
        return normalize_money(self.unit_price * self.quantity)


@dataclass(frozen=True, slots=True)
class Coupon:
    code: str
    percent_off: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        percent = normalize_percentage(self.percent_off)
        object.__setattr__(self, "code", normalize_coupon_code(self.code))
        object.__setattr__(self, "percent_off", percent)

    def discount_for(self, subtotal: Decimal) -> Decimal:
        if not self.active:
            return Decimal("0.00")
        return normalize_money(
            normalize_money(subtotal) * self.percent_off / Decimal("100")
        )


@dataclass(slots=True)
class Order:
    order_id: str
    tenant_id: str
    lines: list[OrderLine] = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT
    coupon: Coupon | None = None

    def __post_init__(self) -> None:
        self.order_id = normalize_required_text(self.order_id, "order id")
        self.tenant_id = normalize_required_text(
            self.tenant_id, "tenant id", casefold=True
        )
        self.lines = list(self.lines)

    @property
    def subtotal(self) -> Decimal:
        return normalize_money(
            sum((line.subtotal for line in self.lines), Decimal("0"))
        )

    @property
    def discount(self) -> Decimal:
        if self.coupon is None:
            return Decimal("0.00")
        return self.coupon.discount_for(self.subtotal)

    @property
    def total(self) -> Decimal:
        return normalize_money(max(Decimal("0"), self.subtotal - self.discount))

    def apply_coupon(self, coupon: Coupon) -> None:
        if self.status is not OrderStatus.DRAFT:
            raise ValueError("coupons can only be changed on draft orders")
        self.coupon = coupon

    def transition_to(self, target: OrderStatus) -> None:
        if target not in _TRANSITIONS[self.status]:
            raise ValueError(f"cannot transition from {self.status} to {target}")
        if target is OrderStatus.CONFIRMED and not self.lines:
            raise ValueError("an empty order cannot be confirmed")
        self.status = target
