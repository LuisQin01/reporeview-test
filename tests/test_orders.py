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


def test_order_line_update_advances_version() -> None:
    order = Order(
        "order-1", "tenant-a", [OrderLine("old", Decimal("10.00"))]
    )

    order.replace_lines(
        [OrderLine("new", Decimal("12.00"))], expected_version=0
    )

    assert [line.sku for line in order.lines] == ["new"]
    assert order.version == 1


def test_order_update_rejects_invalid_version() -> None:
    order = Order("order-1", "tenant-a")

    with pytest.raises(ValueError):
        order.replace_lines([], expected_version=-1)


@pytest.mark.parametrize("percent", [Decimal("-1"), Decimal("100.01")])
def test_coupon_percentage_is_bounded(percent: Decimal) -> None:
    with pytest.raises(ValueError):
        Coupon("code", percent)
