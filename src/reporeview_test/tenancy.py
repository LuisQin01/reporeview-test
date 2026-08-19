"""Tenant ownership primitives."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, TypeVar


class TenantAccessError(PermissionError):
    """Raised when data is accessed through the wrong tenant."""


def normalize_tenant_id(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("tenant id must be a string")
    normalized = value.strip().casefold()
    if not normalized:
        raise ValueError("tenant id must not be empty")
    return normalized


@dataclass(frozen=True, slots=True)
class TenantContext:
    tenant_id: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "tenant_id", normalize_tenant_id(self.tenant_id))


@dataclass(frozen=True, slots=True)
class TenantObject:
    object_id: str
    tenant_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.object_id, str) or not self.object_id.strip():
            raise ValueError("object id must not be empty")
        object.__setattr__(self, "object_id", self.object_id.strip())
        object.__setattr__(self, "tenant_id", normalize_tenant_id(self.tenant_id))


def require_same_tenant(context: TenantContext, item: TenantObject) -> None:
    if context.tenant_id != item.tenant_id:
        raise TenantAccessError(
            f"object {item.object_id} does not belong to tenant {context.tenant_id}"
        )


T = TypeVar("T", bound=TenantObject)


def objects_for_tenant(context: TenantContext, items: Iterable[T]) -> list[T]:
    """Return only objects owned by the current tenant."""

    return [item for item in items if item.tenant_id == context.tenant_id]
