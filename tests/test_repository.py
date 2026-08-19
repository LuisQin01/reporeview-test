import pytest

from reporeview_test.repository import (
    InMemoryObjectRepository,
    StoredObject,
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


def test_repository_gets_object_by_id_for_tenant() -> None:
    repository = InMemoryObjectRepository(
        [StoredObject("one", "tenant-a", {"name": "A"})]
    )
    context = TenantContext("tenant-a")

    item = repository.get_for_tenant(context, " one ")

    assert item is not None
    assert item.data == {"name": "A"}
    assert repository.get_for_tenant(context, "missing") is None


def test_sql_statement_uses_bound_parameters() -> None:
    statement = build_tenant_select(
        " Tenant-A ", status=" Ready ", limit=25, offset=50
    )

    assert "tenant-a" not in statement.text
    assert "ready" not in statement.text
    assert statement.text.count("?") == 4
    assert statement.parameters == ("tenant-a", "ready", 25, 50)


@pytest.mark.parametrize("limit,offset", [(0, 0), (101, 0), (10, -1)])
def test_sql_statement_rejects_invalid_bounds(limit: int, offset: int) -> None:
    with pytest.raises(ValueError):
        build_tenant_select("tenant-a", limit=limit, offset=offset)
