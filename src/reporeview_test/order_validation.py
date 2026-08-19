"""Reusable validation helpers for order inputs."""

from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")


def normalize_money(value: Decimal) -> Decimal:
    """Validate and round a monetary value to cents."""
    if not isinstance(value, Decimal):
        raise TypeError("money values must use Decimal")
    if not value.is_finite():
        raise ValueError("money values must be finite")
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def normalize_required_text(
    value: str, field_name: str, *, casefold: bool = False
) -> str:
    """Strip a required identifier and optionally normalize its case."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must not be empty")
    normalized = value.strip()
    return normalized.casefold() if casefold else normalized


def normalize_coupon_code(value: str) -> str:
    """Normalize a non-empty coupon code for comparisons."""
    if not isinstance(value, str):
        raise TypeError("coupon code must be a string")
    normalized = value.strip().upper()
    if not normalized:
        raise ValueError("coupon code must not be empty")
    return normalized


def validate_positive_quantity(value: int) -> None:
    """Require a positive integer quantity, excluding booleans."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError("quantity must be an integer")
    if value <= 0:
        raise ValueError("quantity must be positive")


def normalize_non_negative_money(value: Decimal, field_name: str) -> Decimal:
    """Normalize a monetary value that cannot be negative."""
    normalized = normalize_money(value)
    if normalized < 0:
        raise ValueError(f"{field_name} must not be negative")
    return normalized


def normalize_percentage(value: Decimal) -> Decimal:
    """Normalize a percentage in the inclusive range from 0 to 100."""
    normalized = normalize_money(value)
    if not Decimal("0") <= normalized <= Decimal("100"):
        raise ValueError("percent off must be between 0 and 100")
    return normalized
