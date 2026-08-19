"""User and role based authorization."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .validation import normalize_identifier


class AuthorizationError(PermissionError):
    """Raised when a user does not have a required permission."""

@dataclass(frozen=True, slots=True)
class Role:
    name: str
    permissions: frozenset[str] = frozenset()
    administrator: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "name", normalize_identifier(self.name, field_name="role name")
        )
        normalized_permissions = frozenset(
            normalize_identifier(permission, field_name="permission")
            for permission in self.permissions
        )
        object.__setattr__(self, "permissions", normalized_permissions)


@dataclass(frozen=True, slots=True)
class User:
    user_id: str
    tenant_id: str
    role_names: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "user_id", normalize_identifier(self.user_id, field_name="user id")
        )
        object.__setattr__(
            self,
            "tenant_id",
            normalize_identifier(self.tenant_id, field_name="tenant id"),
        )
        object.__setattr__(
            self,
            "role_names",
            tuple(
                normalize_identifier(name, field_name="role name")
                for name in self.role_names
            ),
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
        normalized = normalize_identifier(role_name, field_name="role name")
        try:
            return self._roles[normalized]
        except KeyError as exc:
            raise KeyError(f"unknown role: {normalized}") from exc

    def allows(self, user: User, permission: str) -> bool:
        normalized = normalize_identifier(permission, field_name="permission")
        for role_name in user.role_names:
            role = self.get(role_name)
            if role.administrator or normalized in role.permissions:
                return True
        return False

    def require(self, user: User, permission: str) -> None:
        if not self.allows(user, permission):
            raise AuthorizationError(
                f"user {user.user_id} lacks permission "
                f"{normalize_identifier(permission, field_name='permission')}"
            )
