from decimal import Decimal

from reporeview_test.orders import Order, OrderLine
from reporeview_test.reporting import build_order_list


class DictUserDirectory:
    def __init__(self, names: dict[tuple[str, str], str]) -> None:
        self._names = names

    def get_display_name(self, tenant_id: str, user_id: str) -> str | None:
        return self._names.get((tenant_id, user_id))


def test_order_list_includes_customer_names() -> None:
    orders = [
        Order(
            "order-1",
            "tenant-a",
            [OrderLine("sku-1", Decimal("10.00"))],
            customer_id="user-1",
        ),
        Order(
            "order-2",
            "tenant-a",
            [OrderLine("sku-2", Decimal("12.00"))],
            customer_id="user-2",
        ),
    ]
    directory = DictUserDirectory(
        {("tenant-a", "user-1"): "Ada", ("tenant-a", "user-2"): "Grace"}
    )

    items = build_order_list(orders, directory)

    assert [item.customer_name for item in items] == ["Ada", "Grace"]
    assert [item.total for item in items] == [Decimal("10.00"), Decimal("12.00")]


def test_order_list_accepts_orders_without_customer() -> None:
    order = Order("order-1", "tenant-a")

    assert build_order_list([order], DictUserDirectory({}))[0].customer_name is None
