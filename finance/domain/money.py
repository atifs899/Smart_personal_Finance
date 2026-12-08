"""Exact currency conversion (BR-01)."""

from decimal import Decimal, InvalidOperation

from finance.errors import ValidationError

MAX_AMOUNT = Decimal("999999999.99")


def parse_amount(value: object) -> Decimal:
    """Validate a positive amount with at most two fractional places (BR-01)."""
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal, float)):
        raise ValidationError("Enter a numeric amount.", "amount")
    try:
        amount = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    except InvalidOperation:
        raise ValidationError("Enter a numeric amount.", "amount") from None
    if not amount.is_finite() or not 0 < amount <= MAX_AMOUNT:
        raise ValidationError("Amount must be positive and at most 999,999,999.99.", "amount")
    if amount.as_tuple().exponent < -2:
        raise ValidationError("Use at most two decimal places.", "amount")
    return amount


def to_minor(amount: Decimal) -> int:
    """Convert an exact decimal amount to signed cents without rounding."""
    if not amount.is_finite() or amount.as_tuple().exponent < -2:
        raise ValidationError("Use a finite amount with at most two decimal places.", "amount")
    numerator, denominator = amount.as_integer_ratio()
    return numerator * 100 // denominator


def from_minor(value: int) -> Decimal:
    """Convert signed integer cents from SQLite to an exact decimal amount."""
    return Decimal(value).scaleb(-2)


def format_money(amount: Decimal, currency: str) -> str:
    """Display the currency label and a signed amount with two decimal places."""
    return f"{currency} {amount:,.2f}"
