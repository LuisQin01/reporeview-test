"""In-memory and parameterized data-access helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from .tenancy import (
    TenantContext,
    TenantObject,
    normalize_tenant_id,
    objects_for_tenant,
)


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


_SEARCH_SORT_COLUMNS = {
    "object_id": "object_id",
    "tenant_id": "tenant_id",
}


def _like_pattern(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def build_object_search(
    tenant_id: str,
    search_text: str,
    *,
    sort_by: str = "object_id",
    descending: bool = False,
    limit: int = 50,
) -> SqlStatement:
    """Build a validated object search with bound user-provided values."""

    tenant = normalize_tenant_id(tenant_id)
    if not isinstance(search_text, str):
        raise TypeError("search text must be a string")
    search = search_text.strip()
    if not search:
        raise ValueError("search text must not be empty")
    if len(search) > 100:
        raise ValueError("search text must not exceed 100 characters")
    if not isinstance(sort_by, str):
        raise TypeError("sort column must be a string")
    column = _SEARCH_SORT_COLUMNS.get(sort_by.strip().casefold())
    if column is None:
        raise ValueError("unsupported sort column")
    if not isinstance(descending, bool):
        raise TypeError("descending must be a boolean")
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise TypeError("limit must be an integer")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")

    direction = "DESC" if descending else "ASC"
    return SqlStatement(
        "SELECT object_id, tenant_id, data FROM objects "
        "WHERE tenant_id = ? AND object_id LIKE ? ESCAPE '\\' "
        f"ORDER BY {column} {direction} LIMIT ?",
        (tenant, _like_pattern(search), limit),
    )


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
