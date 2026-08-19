"""User and role based authorization."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


class AuthorizationError(PermissionError):
    """Raised when a user does not have a required permission."""


def _normalize_name(value: str, *, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")
    normalized = value.strip().casefold()
    if not normalized:
        raise ValueError(f"{field} must not be empty")
    return normalized


@dataclass(frozen=True, slots=True)
class Role:
    name: str
    permissions: frozenset[str] = frozenset()
    administrator: bool = False
    parent_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _normalize_name(self.name, field="role name"))
        normalized_permissions = frozenset(
            _normalize_name(permission, field="permission")
            for permission in self.permissions
        )
        object.__setattr__(self, "permissions", normalized_permissions)
        object.__setattr__(
            self,
            "parent_names",
            tuple(
                _normalize_name(parent, field="parent role")
                for parent in self.parent_names
            ),
        )


@dataclass(frozen=True, slots=True)
class User:
    user_id: str
    tenant_id: str
    role_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "user_id", _normalize_name(self.user_id, field="user id"))
        object.__setattr__(
            self, "tenant_id", _normalize_name(self.tenant_id, field="tenant id")
        )
        object.__setattr__(
            self,
            "role_names",
            tuple(_normalize_name(name, field="role name") for name in self.role_names),
        )


class RoleDirectory:
    """Stores roles and evaluates a user's assigned roles."""

    def __init__(self, roles: Iterable[Role] = ()) -> None:
        self._roles: dict[str, Role] = {}
        for role in roles:
            self.register(role)

    def register(self, role: Role) -> None:
        if role.name in self._roles:
            raise ValueError(f"role already registered: {role.name}")
        self._roles[role.name] = role

    def get(self, role_name: str) -> Role:
        normalized = _normalize_name(role_name, field="role name")
        try:
            return self._roles[normalized]
        except KeyError as exc:
            raise KeyError(f"unknown role: {normalized}") from exc

    def allows(self, user: User, permission: str) -> bool:
        normalized = _normalize_name(permission, field="permission")
        for role_name in user.role_names:
            permissions, administrator = self._resolve(role_name, ())
            if administrator or normalized in permissions:
                return True
        return False

    def _resolve(
        self, role_name: str, ancestry: tuple[str, ...]
    ) -> tuple[frozenset[str], bool]:
        role = self.get(role_name)
        if role.name in ancestry:
            chain = " -> ".join((*ancestry, role.name))
            raise ValueError(f"cyclic role inheritance: {chain}")

        permissions = set(role.permissions)
        administrator = role.administrator
        for parent_name in role.parent_names:
            parent_permissions, parent_administrator = self._resolve(
                parent_name, (*ancestry, role.name)
            )
            permissions.update(parent_permissions)
            administrator = administrator or parent_administrator
        return frozenset(permissions), administrator

    def require(self, user: User, permission: str) -> None:
        if not self.allows(user, permission):
            raise AuthorizationError(
                f"user {user.user_id} lacks permission "
                f"{_normalize_name(permission, field='permission')}"
            )
