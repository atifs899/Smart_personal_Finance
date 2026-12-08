from decimal import Decimal

import pytest

from finance.domain.budget_calc import (
    REACHED_THRESHOLD_PCT,
    WARNING_THRESHOLD_PCT,
    BudgetEvaluation,
    BudgetStatus,
    evaluate_budget,
    savings_progress,
)
from finance.errors import ValidationError

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("spent", "expected_pct", "expected_remaining", "expected_status"),
    [
        (Decimal("799.99"), "80.00", Decimal("200.01"), BudgetStatus.OK),
        (Decimal("800"), "80.00", Decimal("200"), BudgetStatus.WARNING),
        (Decimal("999.99"), "100.00", Decimal("0.01"), BudgetStatus.WARNING),
        (Decimal("1000"), "100.00", Decimal("0"), BudgetStatus.REACHED),
        (Decimal("1000.01"), "100.00", Decimal("-0.01"), BudgetStatus.EXCEEDED),
        (Decimal("1250.25"), "125.03", Decimal("-250.25"), BudgetStatus.EXCEEDED),
    ],
)
def test_budget_calc_status_boundaries_use_exact_decimal_comparison(
    spent: Decimal,
    expected_pct: str,
    expected_remaining: Decimal,
    expected_status: BudgetStatus,
) -> None:
    """Compare exact Decimal ratios against named thresholds even when rounded pct differs."""
    assert Decimal("80") == WARNING_THRESHOLD_PCT
    assert Decimal("100") == REACHED_THRESHOLD_PCT
    result = evaluate_budget(Decimal("1000"), spent)
    assert result == BudgetEvaluation(
        utilization_pct=Decimal(expected_pct),
        remaining=expected_remaining,
        status=expected_status,
    )
    assert str(result.utilization_pct) == expected_pct


def test_budget_calc_large_allocation_rounds_to_100_but_remains_warning() -> None:
    """99999.99 / 100000.00 displays 100.00% yet stays WARNING (BR-10)."""
    result = evaluate_budget(Decimal("100000.00"), Decimal("99999.99"))
    assert str(result.utilization_pct) == "100.00"
    assert result.remaining == Decimal("0.01")
    assert result.status == BudgetStatus.WARNING


def test_budget_calc_half_up_rounding() -> None:
    """Round utilization percentages with HALF_UP to two decimal places (BR-10)."""
    result = evaluate_budget(Decimal("2000"), Decimal("246.9"))
    assert str(result.utilization_pct) == "12.35"
    assert result.remaining == Decimal("1753.1")
    assert result.status == BudgetStatus.OK


def test_budget_calc_zero_allocation_with_and_without_spend() -> None:
    """Zero allocation returns None pct and EXCEEDED only when spent > 0 (BR-10)."""
    idle = evaluate_budget(Decimal("0"), Decimal("0"))
    assert idle == BudgetEvaluation(None, Decimal("0"), BudgetStatus.OK)

    overspent = evaluate_budget(Decimal("0"), Decimal("25.50"))
    assert overspent == BudgetEvaluation(None, Decimal("-25.50"), BudgetStatus.EXCEEDED)


@pytest.mark.parametrize(
    ("savings", "target", "expected"),
    [
        (Decimal("500"), None, None),
        (Decimal("500"), Decimal("0"), None),
        (Decimal("0"), Decimal("500"), "0.00"),
        (Decimal("246.9"), Decimal("2000"), "12.35"),
        (Decimal("1200"), Decimal("1000"), "120.00"),
    ],
)
def test_savings_progress_handles_missing_zero_and_normal_targets(
    savings: Decimal, target: Decimal | None, expected: str | None
) -> None:
    """Return None when target is absent or zero, else rounded progress pct (BR-11)."""
    result = savings_progress(savings, target)
    if expected is None:
        assert result is None
    else:
        assert str(result) == expected


def test_budget_calc_rejects_non_decimal_or_negative_inputs() -> None:
    """Accept finite non-negative Decimals only."""
    for bad in (1000, 12.5, Decimal("-0.01"), Decimal("Infinity")):
        with pytest.raises(ValidationError):
            evaluate_budget(bad, Decimal("0"))  # type: ignore[arg-type]
        with pytest.raises(ValidationError):
            savings_progress(Decimal("0"), bad)  # type: ignore[arg-type]
