"""Pure budget utilization and savings progress calculations (BR-10, BR-11)."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from finance.errors import ValidationError

WARNING_THRESHOLD_PCT = Decimal("80")
REACHED_THRESHOLD_PCT = Decimal("100")
_CENT = Decimal("0.01")
_HUNDRED = Decimal("100")
_ZERO = Decimal("0")


class BudgetStatus(StrEnum):
    """Budget utilization status levels (BR-10)."""

    OK = "OK"
    WARNING = "WARNING"
    REACHED = "REACHED"
    EXCEEDED = "EXCEEDED"


@dataclass(frozen=True)
class BudgetEvaluation:
    """Calculated utilization percentage, remaining balance and exact status (BR-10)."""

    utilization_pct: Decimal | None
    remaining: Decimal
    status: BudgetStatus


def _non_negative_decimal(value: object, field: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value < _ZERO:
        raise ValidationError("Enter a non-negative Decimal amount.", field)
    return value


def _status_for_amounts(allocated: Decimal, spent: Decimal) -> BudgetStatus:
    if allocated == _ZERO:
        return BudgetStatus.EXCEEDED if spent > _ZERO else BudgetStatus.OK
    scaled_spent = spent * _HUNDRED
    if scaled_spent < allocated * WARNING_THRESHOLD_PCT:
        return BudgetStatus.OK
    if scaled_spent < allocated * REACHED_THRESHOLD_PCT:
        return BudgetStatus.WARNING
    if scaled_spent == allocated * REACHED_THRESHOLD_PCT:
        return BudgetStatus.REACHED
    return BudgetStatus.EXCEEDED


def evaluate_budget(allocated: Decimal, spent: Decimal) -> BudgetEvaluation:
    """Evaluate budget utilization, remaining amount and exact status (BR-10)."""
    valid_allocated = _non_negative_decimal(allocated, "allocated")
    valid_spent = _non_negative_decimal(spent, "spent")
    remaining = valid_allocated - valid_spent
    status = _status_for_amounts(valid_allocated, valid_spent)
    if valid_allocated == _ZERO:
        return BudgetEvaluation(utilization_pct=None, remaining=remaining, status=status)
    utilization_pct = (valid_spent / valid_allocated * _HUNDRED).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )
    return BudgetEvaluation(utilization_pct=utilization_pct, remaining=remaining, status=status)


def savings_progress(savings: Decimal, target: Decimal | None) -> Decimal | None:
    """Return savings progress percentage (2 dp, HALF_UP) or None when no target (BR-11)."""
    valid_savings = _non_negative_decimal(savings, "savings")
    if target is None:
        return None
    valid_target = _non_negative_decimal(target, "target")
    if valid_target == _ZERO:
        return None
    return (valid_savings / valid_target * _HUNDRED).quantize(_CENT, rounding=ROUND_HALF_UP)
