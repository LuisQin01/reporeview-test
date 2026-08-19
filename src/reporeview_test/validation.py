"""Shared validation and normalization helpers."""

from __future__ import annotations


def require_text(value: str, *, field_name: str) -> str:
    """Return trimmed text or raise a field-specific validation error."""

    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty")
    return normalized


def normalize_identifier(value: str, *, field_name: str) -> str:
    """Return a trimmed, case-insensitive identifier."""

    return require_text(value, field_name=field_name).casefold()
