from decimal import Decimal

import pytest

from finance.domain.money import format_money, from_minor, parse_amount, to_minor
from finance.errors import ValidationError

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, "1"),
        ("12.50", "12.50"),
        (0.1, "0.10"),
        (Decimal("0.01"), "0.01"),
        ("999999999.99", "999999999.99"),
    ],
)
def test_amount_valid_round_trips(value: object, expected: str) -> None:
    """Conversion preserves every valid cent (BR-01)."""
    amount = parse_amount(value)
    assert amount == Decimal(expected)
    assert from_minor(to_minor(amount)) == amount


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        False,
        "",
        "abc",
        0,
        "-0.01",
        "0.001",
        "1.000",
        "1000000000.00",
        "NaN",
        "sNaN",
        "Infinity",
        float("-inf"),
    ],
)
def test_amount_invalid_rejected(value: object) -> None:
    """Reject unsupported values and values beyond either bound."""
    with pytest.raises(ValidationError):
        parse_amount(value)


@pytest.mark.parametrize(
    ("minor", "expected"), [(0, "PKR 0.00"), (-1, "PKR -0.01"), (123456, "PKR 1,234.56")]
)
def test_money_signed_values_formatted(minor: int, expected: str) -> None:
    """Zero and signed totals retain their cents for display."""
    assert to_minor(from_minor(minor)) == minor
    assert format_money(from_minor(minor), "PKR") == expected


def test_to_minor_fractional_cent_rejected() -> None:
    """Conversion never silently drops fractional cents."""
    with pytest.raises(ValidationError):
        to_minor(Decimal("0.009"))
