"""Authenticated period financial summaries (FR-06)."""

from sqlite3 import Connection

from finance.db.errors import database_operation
from finance.domain.money import from_minor
from finance.domain.periods import Period, custom_period
from finance.domain.summary_calc import Summary, calculate_summary
from finance.errors import ValidationError
from finance.models.enums import TxnType
from finance.repositories import transaction_repo
from finance.security.authorization import AuthContext


def get_summary(ctx: AuthContext, conn: Connection, period: Period) -> Summary:
    """Compute income, expense, net, savings and rate from persisted rows (FR-06, BR-07, BR-08)."""
    if not isinstance(period, Period):
        raise ValidationError("Provide a valid period.", "period")
    valid_period = custom_period(period.start, period.end)
    with database_operation():
        totals = transaction_repo.sum_by_type(conn, ctx.user_id, valid_period)
    total_income = from_minor(totals.get(TxnType.INCOME, 0))
    total_expense = from_minor(totals.get(TxnType.EXPENSE, 0))
    return calculate_summary(total_income, total_expense)
