from decimal import Decimal

import pytest

from reporeview_test.orders import Coupon, Order, OrderLine, OrderStatus


def test_order_calculates_discounted_total() -> None:
    order = Order(
        "order-1",
        "tenant-a",
        [OrderLine("sku-1", Decimal("12.50"), 2)],
    )
    order.apply_coupon(Coupon(" save10 ", Decimal("10")))

    assert order.subtotal == Decimal("25.00")
    assert order.discount == Decimal("2.50")
    assert order.total == Decimal("22.50")


def test_inactive_coupon_does_not_discount() -> None:
    order = Order(
        "order-1", "tenant-a", [OrderLine("sku-1", Decimal("10.00"))]
    )
    order.apply_coupon(Coupon("old", Decimal("50"), active=False))

    assert order.total == Decimal("10.00")


@pytest.mark.parametrize(
    "subtotal,expected_discount",
    [
        (Decimal("49.99"), Decimal("0.00")),
        (Decimal("50.01"), Decimal("5.00")),
    ],
)
def test_coupon_can_require_a_minimum_subtotal(
    subtotal: Decimal, expected_discount: Decimal
) -> None:
    coupon = Coupon(
        "save10", Decimal("10"), minimum_subtotal=Decimal("50.00")
    )

    assert coupon.discount_for(subtotal) == expected_discount


def test_order_state_transitions_are_enforced() -> None:
    order = Order(
        "order-1", "tenant-a", [OrderLine("sku-1", Decimal("10.00"))]
    )

    order.transition_to(OrderStatus.CONFIRMED)
    order.transition_to(OrderStatus.PAID)
    assert order.status is OrderStatus.PAID
    with pytest.raises(ValueError):
        order.transition_to(OrderStatus.CANCELLED)


def test_empty_order_cannot_be_confirmed() -> None:
    order = Order("order-1", "tenant-a")

    with pytest.raises(ValueError):
        order.transition_to(OrderStatus.CONFIRMED)


@pytest.mark.parametrize("percent", [Decimal("-1"), Decimal("100.01")])
def test_coupon_percentage_is_bounded(percent: Decimal) -> None:
    with pytest.raises(ValueError):
        Coupon("code", percent)
