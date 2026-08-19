"""In-memory and parameterized data-access helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .tenancy import TenantContext, TenantObject, objects_for_tenant


@dataclass(frozen=True, slots=True)
class StoredObject(TenantObject):
    data: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        TenantObject.__post_init__(self)
        object.__setattr__(self, "data", dict(self.data))


class InMemoryObjectRepository:
    """A small repository with tenant-scoped collection access."""

    def __init__(self, items: Iterable[StoredObject] = ()) -> None:
        self._items: dict[str, StoredObject] = {}
        for item in items:
            self.add(item)

    def add(self, item: StoredObject) -> None:
        if item.object_id in self._items:
            raise ValueError(f"object already exists: {item.object_id}")
        self._items[item.object_id] = item

    def list_for_tenant(self, context: TenantContext) -> list[StoredObject]:
        return objects_for_tenant(context, self._items.values())

    def get_for_tenant(
        self, context: TenantContext, object_id: str
    ) -> StoredObject | None:
        """Return an object by identifier within a tenant query."""

        if not isinstance(object_id, str):
            raise TypeError("object id must be a string")
        normalized = object_id.strip()
        if not normalized:
            raise ValueError("object id must not be empty")
        return self._items.get(normalized)

    def remove_for_tenant(self, context: TenantContext, object_id: str) -> bool:
        item = self._items.get(object_id)
        if item is None or item.tenant_id != context.tenant_id:
            return False
        del self._items[object_id]
        return True


@dataclass(frozen=True, slots=True)
class SqlStatement:
    text: str
    parameters: tuple[object, ...]


def build_tenant_select(
    tenant_id: str,
    *,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> SqlStatement:
    """Build a statement whose values are always bound parameters."""

    if not tenant_id.strip():
        raise ValueError("tenant id must not be empty")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("offset must not be negative")

    clauses = ["tenant_id = ?"]
    parameters: list[object] = [tenant_id.strip().casefold()]
    if status is not None:
        clauses.append("status = ?")
        parameters.append(status.strip().casefold())
    parameters.extend((limit, offset))
    return SqlStatement(
        "SELECT object_id, tenant_id, data FROM objects WHERE "
        + " AND ".join(clauses)
        + " ORDER BY object_id LIMIT ? OFFSET ?",
        tuple(parameters),
    )
