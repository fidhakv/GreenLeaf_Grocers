from datetime import date
from decimal import Decimal, InvalidOperation


def parse_nonnegative_int(value, field_name):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a whole number.")
    if parsed < 0:
        raise ValueError(f"{field_name} cannot be negative.")
    return parsed


def parse_price(value):
    try:
        price = Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Price must be a valid amount.")
    if not price.is_finite() or price <= 0:
        raise ValueError("Price must be greater than zero.")
    return price


def parse_expiry(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("Expiry date must be a valid date.")
