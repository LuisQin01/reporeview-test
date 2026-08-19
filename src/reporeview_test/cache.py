"""Tenant-aware in-memory caching."""

from __future__ import annotations

from dataclasses import dataclass
from time import monotonic
from typing import Callable, Generic, TypeVar


T = TypeVar("T")


@dataclass(slots=True)
class _Entry(Generic[T]):
    value: T
    expires_at: float | None


class TenantCache(Generic[T]):
    """Keeps keys isolated by tenant and supports monotonic TTLs."""

    def __init__(self, *, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._entries: dict[tuple[str, str], _Entry[T]] = {}
        self._resources: dict[str, T] = {}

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

    def set_resource(self, tenant_id: str, resource_id: str, value: T) -> None:
        """Cache a value using a domain resource identifier."""

        self._part(tenant_id, field_name="tenant id")
        resource_key = self._part(resource_id, field_name="resource id")
        self._resources[resource_key] = value

    def get_resource(
        self,
        tenant_id: str,
        resource_id: str,
        default: T | None = None,
    ) -> T | None:
        """Return a cached domain resource value."""

        self._part(tenant_id, field_name="tenant id")
        resource_key = self._part(resource_id, field_name="resource id")
        return self._resources.get(resource_key, default)
