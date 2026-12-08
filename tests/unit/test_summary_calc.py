from decimal import Decimal

import pytest

from finance.domain.summary_calc import Summary, calculate_summary
from finance.errors import ValidationError

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("income", "expense", "net", "savings", "rate"),
    [
        (Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"), None),
        (Decimal("1500.00"), Decimal("0"), Decimal("1500.00"), Decimal("1500.00"), Decimal("1")),
        (Decimal("0"), Decimal("400.00"), Decimal("-400.00"), Decimal("0"), None),
        (
            Decimal("1000.00"),
            Decimal("250.00"),
            Decimal("750.00"),
            Decimal("750.00"),
            Decimal("0.75"),
        ),
        (Decimal("500.00"), Decimal("800.00"), Decimal("-300.00"), Decimal("0"), Decimal("0")),
    ],
)
def test_summary_calc_cases_match_business_rule(
    income: Decimal,
    expense: Decimal,
    net: Decimal,
    savings: Decimal,
    rate: Decimal | None,
) -> None:
    """Compute net balance, clamped savings, and savings rate across all boundary shapes (BR-08)."""
    result = calculate_summary(income, expense)
    assert result == Summary(
        total_income=income,
        total_expense=expense,
        net_balance=net,
        savings=savings,
        savings_rate=rate,
    )


@pytest.mark.parametrize(
    ("income", "expense"),
    [
        (100, Decimal("0")),
        (Decimal("0"), 10.5),
        (Decimal("-1"), Decimal("0")),
        (Decimal("NaN"), Decimal("0")),
    ],
)
def test_summary_calc_rejects_non_decimal_or_negative_inputs(
    income: object, expense: object
) -> None:
    """Accept finite non-negative Decimals only."""
    with pytest.raises(ValidationError):
        calculate_summary(income, expense)  # type: ignore[arg-type]
