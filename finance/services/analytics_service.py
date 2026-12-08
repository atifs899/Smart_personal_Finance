"""Authenticated category and monthly transaction analytics (FR-08, BR-12)."""

from dataclasses import dataclass
from decimal import Decimal
from sqlite3 import Connection

from finance.db.errors import database_operation
from finance.domain.money import from_minor
from finance.domain.periods import Period
from finance.errors import ValidationError
from finance.models.enums import TxnType
from finance.models.records import Category
from finance.repositories import transaction_repo
from finance.security.authorization import AuthContext
from finance.services import category_service


@dataclass(frozen=True)
class CategoryBreakdown:
    """Expense total and category for one authenticated owner (BR-12)."""

    category: Category
    amount: Decimal
    amount_minor: int


@dataclass(frozen=True)
class MonthlyTrend:
    """Income and expense totals for a calendar month (BR-12)."""

    month: str
    income: Decimal
    expense: Decimal
    income_minor: int
    expense_minor: int


def _validate_period(period: Period) -> None:
    if not isinstance(period, Period):
        raise ValidationError("Provide a valid period.", "period")


def get_category_breakdown(
    ctx: AuthContext, conn: Connection, period: Period
) -> list[CategoryBreakdown]:
    """Return owned expense totals grouped by category for the selected period (BR-12)."""
    _validate_period(period)
    with database_operation():
        totals = transaction_repo.expense_by_category(conn, ctx.user_id, period)
    categories = {item.id: item for item in category_service.list_categories(ctx, conn)}
    return [
        CategoryBreakdown(categories[category_id], from_minor(amount), amount)
        for category_id, amount in sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    ]


def get_monthly_trend(ctx: AuthContext, conn: Connection, period: Period) -> list[MonthlyTrend]:
    """Return owner-scoped income and expense totals grouped by month (BR-12)."""
    _validate_period(period)
    with database_operation():
        totals = transaction_repo.sums_by_month(conn, ctx.user_id, period)
    months = sorted({month for month, _ in totals})
    return [
        MonthlyTrend(
            month=month,
            income=from_minor(totals.get((month, TxnType.INCOME), 0)),
            expense=from_minor(totals.get((month, TxnType.EXPENSE), 0)),
            income_minor=totals.get((month, TxnType.INCOME), 0),
            expense_minor=totals.get((month, TxnType.EXPENSE), 0),
        )
        for month in months
    ]
