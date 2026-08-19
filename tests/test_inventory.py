from decimal import Decimal

import pytest

from reporeview_test.inventory import (
    InsufficientStockError,
    Inventory,
    OrderPlacementService,
)
from reporeview_test.orders import OrderLine


def test_order_placement_reserves_inventory() -> None:
    inventory = Inventory({"sku-1": 5})
    service = OrderPlacementService(inventory)

    order = service.place_order(
        "order-1",
        "tenant-a",
        [OrderLine("sku-1", Decimal("10.00"), quantity=2)],
    )

    assert order.order_id == "order-1"
    assert inventory.available("sku-1") == 3
    assert service.get_order("order-1") is order


def test_failed_reservation_leaves_inventory_unchanged() -> None:
    inventory = Inventory({"sku-1": 5, "sku-2": 1})
    service = OrderPlacementService(inventory)

    with pytest.raises(InsufficientStockError):
        service.place_order(
            "order-1",
            "tenant-a",
            [
                OrderLine("sku-1", Decimal("10.00"), quantity=2),
                OrderLine("sku-2", Decimal("5.00"), quantity=2),
            ],
        )

    assert inventory.available("sku-1") == 5
    assert inventory.available("sku-2") == 1
