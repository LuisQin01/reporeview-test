import pytest

from reporeview_test.webhooks import WebhookEvent, WebhookProcessor


def test_webhook_is_processed_once_per_tenant() -> None:
    processor = WebhookProcessor()
    handled: list[str] = []
    first = WebhookEvent("event-1", "tenant-a", "Order.Created")
    other_tenant = WebhookEvent("event-1", "tenant-b", "order.created")

    assert processor.process(first, lambda event: handled.append(event.tenant_id))
    assert not processor.process(first, lambda event: handled.append("duplicate"))
    assert processor.process(
        other_tenant, lambda event: handled.append(event.tenant_id)
    )
    assert handled == ["tenant-a", "tenant-b"]


def test_failed_handler_does_not_mark_event_processed() -> None:
    processor = WebhookProcessor()
    event = WebhookEvent("event-1", "tenant-a", "order.created")

    def fail(_: WebhookEvent) -> None:
        raise RuntimeError("temporary failure")

    with pytest.raises(RuntimeError):
        processor.process(event, fail)
    assert not processor.was_processed(event)


def test_event_values_are_normalized() -> None:
    event = WebhookEvent(" event-1 ", " Tenant-A ", " Order.Created ")

    assert event.event_id == "event-1"
    assert event.tenant_id == "tenant-a"
    assert event.topic == "order.created"
