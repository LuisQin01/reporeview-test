"""Order state, money, and discount calculations."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import StrEnum


CENT = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    if not isinstance(value, Decimal):
        raise TypeError("money values must use Decimal")
    if not value.is_finite():
        raise ValueError("money values must be finite")
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def _normalize_code(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("coupon code must be a string")
    normalized = value.strip().upper()
    if not normalized:
        raise ValueError("coupon code must not be empty")
    return normalized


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
        if not isinstance(self.sku, str) or not self.sku.strip():
            raise ValueError("sku must not be empty")
        if not isinstance(self.quantity, int) or isinstance(self.quantity, bool):
            raise TypeError("quantity must be an integer")
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")
        price = _money(self.unit_price)
        if price < 0:
            raise ValueError("unit price must not be negative")
        object.__setattr__(self, "sku", self.sku.strip())
        object.__setattr__(self, "unit_price", price)

    @property
    def subtotal(self) -> Decimal:
        return _money(self.unit_price * self.quantity)


@dataclass(frozen=True, slots=True)
class Coupon:
    code: str
    percent_off: Decimal
    active: bool = True

    def __post_init__(self) -> None:
        percent = _money(self.percent_off)
        if not Decimal("0") <= percent <= Decimal("100"):
            raise ValueError("percent off must be between 0 and 100")
        object.__setattr__(self, "code", _normalize_code(self.code))
        object.__setattr__(self, "percent_off", percent)

    def discount_for(self, subtotal: Decimal) -> Decimal:
        if not self.active:
            return Decimal("0.00")
        return _money(_money(subtotal) * self.percent_off / Decimal("100"))


@dataclass(slots=True)
class Order:
    order_id: str
    tenant_id: str
    lines: list[OrderLine] = field(default_factory=list)
    status: OrderStatus = OrderStatus.DRAFT
    coupon: Coupon | None = None
    version: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.order_id, str) or not self.order_id.strip():
            raise ValueError("order id must not be empty")
        if not isinstance(self.tenant_id, str) or not self.tenant_id.strip():
            raise ValueError("tenant id must not be empty")
        if not isinstance(self.version, int) or isinstance(self.version, bool):
            raise TypeError("version must be an integer")
        if self.version < 0:
            raise ValueError("version must not be negative")
        self.order_id = self.order_id.strip()
        self.tenant_id = self.tenant_id.strip().casefold()
        self.lines = list(self.lines)

    @property
    def subtotal(self) -> Decimal:
        return _money(sum((line.subtotal for line in self.lines), Decimal("0")))

    @property
    def discount(self) -> Decimal:
        if self.coupon is None:
            return Decimal("0.00")
        return self.coupon.discount_for(self.subtotal)

    @property
    def total(self) -> Decimal:
        return _money(max(Decimal("0"), self.subtotal - self.discount))

    def apply_coupon(self, coupon: Coupon) -> None:
        if self.status is not OrderStatus.DRAFT:
            raise ValueError("coupons can only be changed on draft orders")
        self.coupon = coupon

    def replace_lines(
        self, lines: list[OrderLine], *, expected_version: int
    ) -> None:
        """Replace draft order lines and advance the order version."""

        if not isinstance(expected_version, int) or isinstance(expected_version, bool):
            raise TypeError("expected version must be an integer")
        if expected_version < 0:
            raise ValueError("expected version must not be negative")
        if self.status is not OrderStatus.DRAFT:
            raise ValueError("only draft orders can be updated")
        self.lines = list(lines)
        self.version += 1

    def transition_to(self, target: OrderStatus) -> None:
        if target not in _TRANSITIONS[self.status]:
            raise ValueError(f"cannot transition from {self.status} to {target}")
        if target is OrderStatus.CONFIRMED and not self.lines:
            raise ValueError("an empty order cannot be confirmed")
        self.status = target
