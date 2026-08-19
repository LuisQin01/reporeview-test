import sqlite3

import pytest

from reporeview_test.repository import (
    InMemoryObjectRepository,
    StoredObject,
    build_object_search,
    build_tenant_select,
)
from reporeview_test.tenancy import TenantContext


def test_repository_lists_and_removes_within_tenant() -> None:
    repository = InMemoryObjectRepository(
        [
            StoredObject("one", "tenant-a", {"name": "A"}),
            StoredObject("two", "tenant-b", {"name": "B"}),
        ]
    )

    assert [item.object_id for item in repository.list_for_tenant(TenantContext("tenant-a"))] == [
        "one"
    ]
    assert not repository.remove_for_tenant(TenantContext("tenant-a"), "two")
    assert repository.remove_for_tenant(TenantContext("tenant-a"), "one")


def test_repository_rejects_duplicate_object_ids() -> None:
    repository = InMemoryObjectRepository([StoredObject("one", "tenant-a")])

    with pytest.raises(ValueError):
        repository.add(StoredObject("one", "tenant-a"))


def test_sql_statement_uses_bound_parameters() -> None:
    statement = build_tenant_select(
        " Tenant-A ", status=" Ready ", limit=25, offset=50
    )

    assert "tenant-a" not in statement.text
    assert "ready" not in statement.text
    assert statement.text.count("?") == 4
    assert statement.parameters == ("tenant-a", "ready", 25, 50)


def test_object_search_binds_values_and_validates_ordering() -> None:
    statement = build_object_search(
        " Tenant-A ",
        " report_100% ",
        sort_by="object_id",
        descending=True,
        limit=25,
    )

    assert "report_100%" not in statement.text
    assert "ORDER BY object_id DESC LIMIT ?" in statement.text
    assert statement.text.count("?") == 3
    assert statement.parameters == ("tenant-a", r"%report\_100\%%", 25)


@pytest.mark.parametrize(
    "kwargs,error_type",
    [
        ({"sort_by": "created_at"}, ValueError),
        ({"limit": 0}, ValueError),
        ({"descending": "yes"}, TypeError),
    ],
)
def test_object_search_rejects_invalid_options(
    kwargs: dict[str, object], error_type: type[Exception]
) -> None:
    with pytest.raises(error_type):
        build_object_search("tenant-a", "report", **kwargs)  # type: ignore[arg-type]


def test_object_search_requires_non_empty_text() -> None:
    with pytest.raises(ValueError):
        build_object_search("tenant-a", "   ")


def test_object_search_statement_executes_with_sqlite() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE objects (object_id TEXT, tenant_id TEXT, data TEXT)"
    )
    connection.executemany(
        "INSERT INTO objects VALUES (?, ?, ?)",
        [
            ("report_100%", "tenant-a", "first"),
            ("reportX1000", "tenant-a", "second"),
            ("report_100%", "tenant-b", "third"),
        ],
    )
    statement = build_object_search("tenant-a", "report_100%")

    rows = connection.execute(statement.text, statement.parameters).fetchall()

    assert rows == [("report_100%", "tenant-a", "first")]


@pytest.mark.parametrize("limit,offset", [(0, 0), (101, 0), (10, -1)])
def test_sql_statement_rejects_invalid_bounds(limit: int, offset: int) -> None:
    with pytest.raises(ValueError):
        build_tenant_select("tenant-a", limit=limit, offset=offset)
