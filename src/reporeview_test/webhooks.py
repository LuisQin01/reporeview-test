"""Idempotent webhook processing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Iterable, Mapping


def _normalize_topic(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("topic must be a string")
    normalized = value.strip().casefold()
    if not normalized:
        raise ValueError("topic must not be empty")
    return normalized


def _required_text(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    return normalized


@dataclass(frozen=True, slots=True)
class WebhookEvent:
    event_id: str
    tenant_id: str
    topic: str
    payload: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "event_id", _required_text(self.event_id, field_name="event id")
        )
        object.__setattr__(
            self,
            "tenant_id",
            _required_text(self.tenant_id, field_name="tenant id").casefold(),
        )
        object.__setattr__(self, "topic", _normalize_topic(self.topic))
        object.__setattr__(self, "payload", dict(self.payload))


class WebhookProcessor:
    """Processes each tenant/event pair at most once."""

    def __init__(self) -> None:
        self._processed: set[tuple[str, str]] = set()

    def process(
        self,
        event: WebhookEvent,
        handler: Callable[[WebhookEvent], None],
    ) -> bool:
        key = (event.tenant_id, event.event_id)
        if key in self._processed:
            return False
        handler(event)
        self._processed.add(key)
        return True

    def was_processed(self, event: WebhookEvent) -> bool:
        return (event.tenant_id, event.event_id) in self._processed

    def process_batch(
        self,
        events: Iterable[WebhookEvent],
        handler: Callable[[WebhookEvent], None],
    ) -> int:
        """Process new events from a batch and return the handled count."""

        handled = 0
        for event in events:
            key = (event.tenant_id, event.event_id)
            if key in self._processed:
                continue
            self._processed.add(key)
            handler(event)
            handled += 1
        return handled
