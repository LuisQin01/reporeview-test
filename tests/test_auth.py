import pytest

from reporeview_test.auth import AuthorizationError, Role, RoleDirectory, User


def test_roles_are_normalized_and_permissions_are_checked() -> None:
    directory = RoleDirectory([Role(" Support ", frozenset({"Orders:Read"}))])
    user = User(" USER-1 ", "Tenant-A", ("SUPPORT",))

    assert directory.allows(user, " orders:read ")
    assert not directory.allows(user, "orders:write")


def test_administrator_role_allows_any_valid_permission() -> None:
    directory = RoleDirectory([Role("admin", administrator=True)])
    user = User("user-1", "tenant-a", ("admin",))

    assert directory.allows(user, "orders:delete")


def test_require_raises_for_missing_permission() -> None:
    directory = RoleDirectory([Role("viewer", frozenset({"orders:read"}))])
    user = User("user-1", "tenant-a", ("viewer",))

    with pytest.raises(AuthorizationError):
        directory.require(user, "orders:write")


def test_duplicate_and_unknown_roles_are_rejected() -> None:
    directory = RoleDirectory([Role("viewer")])

    with pytest.raises(ValueError):
        directory.register(Role(" Viewer "))
    with pytest.raises(KeyError):
        directory.get("missing")


def test_role_inherits_parent_permissions() -> None:
    directory = RoleDirectory(
        [
            Role("support", frozenset({"orders:read"})),
            Role("support-lead", parent_names=("support",)),
        ]
    )
    user = User("user-1", "tenant-a", ("support-lead",))

    assert directory.allows(user, "orders:read")
    assert not directory.allows(user, "orders:write")


def test_cyclic_role_inheritance_is_rejected() -> None:
    directory = RoleDirectory(
        [
            Role("one", parent_names=("two",)),
            Role("two", parent_names=("one",)),
        ]
    )
    user = User("user-1", "tenant-a", ("one",))

    with pytest.raises(ValueError, match="cyclic role inheritance"):
        directory.allows(user, "orders:read")
