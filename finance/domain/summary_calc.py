"""Pure period summary calculations (BR-08)."""

from dataclasses import dataclass
from decimal import Decimal

from finance.errors import ValidationError


@dataclass(frozen=True)
class Summary:
    """Income, expense, net balance, savings and savings rate for a period (BR-08)."""

    total_income: Decimal
    total_expense: Decimal
    net_balance: Decimal
    savings: Decimal
    savings_rate: Decimal | None


def _non_negative_decimal(value: object, field: str) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value < Decimal("0"):
        raise ValidationError("Enter a non-negative Decimal amount.", field)
    return value


def calculate_summary(total_income: Decimal, total_expense: Decimal) -> Summary:
    """Compute net balance, non-negative savings and savings rate from Decimal totals (BR-08)."""
    income = _non_negative_decimal(total_income, "total_income")
    expense = _non_negative_decimal(total_expense, "total_expense")
    net_balance = income - expense
    savings = max(net_balance, Decimal("0"))
    savings_rate = None if income == Decimal("0") else savings / income
    return Summary(
        total_income=income,
        total_expense=expense,
        net_balance=net_balance,
        savings=savings,
        savings_rate=savings_rate,
    )
