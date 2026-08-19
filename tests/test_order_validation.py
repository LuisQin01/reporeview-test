from decimal import Decimal

import pytest

from reporeview_test.order_validation import (
    normalize_coupon_code,
    normalize_money,
    normalize_non_negative_money,
    normalize_percentage,
    normalize_required_text,
    validate_positive_quantity,
)
from reporeview_test.orders import Order, OrderLine


def test_text_normalization_supports_identifiers_and_tenants() -> None:
    assert normalize_required_text(" order-1 ", "order id") == "order-1"
    assert normalize_required_text(" Tenant-A ", "tenant id", casefold=True) == (
        "tenant-a"
    )


@pytest.mark.parametrize("value", ["", "   ", None])
def test_required_text_rejects_empty_values(value: object) -> None:
    with pytest.raises(ValueError, match="order id must not be empty"):
        normalize_required_text(value, "order id")  # type: ignore[arg-type]


def test_coupon_code_is_normalized() -> None:
    assert normalize_coupon_code(" save10 ") == "SAVE10"


@pytest.mark.parametrize("value", [0, -1])
def test_quantity_must_be_positive(value: int) -> None:
    with pytest.raises(ValueError, match="quantity must be positive"):
        validate_positive_quantity(value)


@pytest.mark.parametrize("value", [True, Decimal("1")])
def test_quantity_must_be_an_integer(value: object) -> None:
    with pytest.raises(TypeError, match="quantity must be an integer"):
        validate_positive_quantity(value)  # type: ignore[arg-type]


def test_money_helpers_round_and_enforce_bounds() -> None:
    assert normalize_money(Decimal("1.235")) == Decimal("1.24")
    assert normalize_non_negative_money(Decimal("0"), "price") == Decimal("0.00")
    assert normalize_percentage(Decimal("100")) == Decimal("100.00")


@pytest.mark.parametrize("value", [Decimal("NaN"), Decimal("Infinity")])
def test_money_must_be_finite(value: Decimal) -> None:
    with pytest.raises(ValueError, match="money values must be finite"):
        normalize_money(value)


def test_order_models_use_shared_validation() -> None:
    line = OrderLine(" sku-1 ", Decimal("9.999"), 2)
    order = Order(" order-1 ", " Tenant-A ", [line])

    assert line.sku == "sku-1"
    assert line.unit_price == Decimal("10.00")
    assert order.order_id == "order-1"
    assert order.tenant_id == "tenant-a"
