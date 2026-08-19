"""Idempotent webhook processing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Mapping

from .validation import normalize_identifier, require_text


@dataclass(frozen=True, slots=True)
class WebhookEvent:
    event_id: str
    tenant_id: str
    topic: str
    payload: Mapping[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "event_id", require_text(self.event_id, field_name="event id")
        )
        object.__setattr__(
            self,
            "tenant_id",
            normalize_identifier(self.tenant_id, field_name="tenant id"),
        )
        object.__setattr__(
            self, "topic", normalize_identifier(self.topic, field_name="topic")
        )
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
