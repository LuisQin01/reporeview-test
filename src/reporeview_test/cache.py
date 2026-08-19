"""Tenant-aware in-memory caching."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from time import monotonic
from typing import Callable, Generic, TypeVar


T = TypeVar("T")


def _require_utc(value: datetime, *, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError(f"{field_name} must be timezone-aware UTC")


def is_expired_at_utc(
    expires_at_utc: datetime, *, now: datetime | None = None
) -> bool:
    """Return whether a UTC expiration timestamp has elapsed."""

    if not isinstance(expires_at_utc, datetime):
        raise TypeError("expiration must be a datetime")
    _require_utc(expires_at_utc, field_name="expiration")

    current = now if now is not None else datetime.now()
    if current.tzinfo is not None:
        _require_utc(current, field_name="current time")
        current = current.replace(tzinfo=None)
    return current >= expires_at_utc.replace(tzinfo=None)


@dataclass(slots=True)
class _Entry(Generic[T]):
    value: T
    expires_at: float | None


class TenantCache(Generic[T]):
    """Keeps keys isolated by tenant and supports monotonic TTLs."""

    def __init__(self, *, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._entries: dict[tuple[str, str], _Entry[T]] = {}

    @staticmethod
    def _part(value: str, *, field_name: str) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string")
        normalized = value.strip().casefold()
        if not normalized:
            raise ValueError(f"{field_name} must not be empty")
        return normalized

    def set(self, tenant_id: str, key: str, value: T, *, ttl: float | None = None) -> None:
        if ttl is not None and ttl <= 0:
            raise ValueError("ttl must be positive")
        cache_key = (
            self._part(tenant_id, field_name="tenant id"),
            self._part(key, field_name="cache key"),
        )
        expires_at = self._clock() + ttl if ttl is not None else None
        self._entries[cache_key] = _Entry(value, expires_at)

    def get(self, tenant_id: str, key: str, default: T | None = None) -> T | None:
        cache_key = (
            self._part(tenant_id, field_name="tenant id"),
            self._part(key, field_name="cache key"),
        )
        entry = self._entries.get(cache_key)
        if entry is None:
            return default
        if entry.expires_at is not None and self._clock() >= entry.expires_at:
            del self._entries[cache_key]
            return default
        return entry.value

    def delete(self, tenant_id: str, key: str) -> bool:
        cache_key = (
            self._part(tenant_id, field_name="tenant id"),
            self._part(key, field_name="cache key"),
        )
        return self._entries.pop(cache_key, None) is not None
