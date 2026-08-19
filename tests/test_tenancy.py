import pytest

from reporeview_test.tenancy import (
    TenantAccessError,
    TenantContext,
    TenantObject,
    objects_for_tenant,
    require_same_tenant,
)


def test_objects_are_filtered_to_the_current_tenant() -> None:
    context = TenantContext(" Tenant-A ")
    items = [
        TenantObject("one", "tenant-a"),
        TenantObject("two", "tenant-b"),
        TenantObject("three", "TENANT-A"),
    ]

    assert [item.object_id for item in objects_for_tenant(context, items)] == [
        "one",
        "three",
    ]


def test_cross_tenant_object_is_rejected() -> None:
    with pytest.raises(TenantAccessError):
        require_same_tenant(
            TenantContext("tenant-a"), TenantObject("object-1", "tenant-b")
        )


def test_tenant_identifiers_must_not_be_empty() -> None:
    with pytest.raises(ValueError):
        TenantContext("   ")
