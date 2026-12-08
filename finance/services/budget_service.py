"""Authenticated budget management (FR-05)."""

from dataclasses import dataclass
from datetime import date as calendar_date
from datetime import datetime
from decimal import Decimal, InvalidOperation
from sqlite3 import Connection

from finance import clock
from finance.db.errors import database_operation
from finance.domain.budget_calc import BudgetEvaluation, evaluate_budget, savings_progress
from finance.domain.money import MAX_AMOUNT, from_minor, parse_amount, to_minor
from finance.domain.periods import (
    budget_period_start,
    month_period,
    parse_date,
    week_period,
)
from finance.errors import NotFoundError, ValidationError
from finance.models.enums import PeriodType, TxnType
from finance.models.records import Budget
from finance.repositories import budget_repo, category_repo, transaction_repo
from finance.security.authorization import AuthContext
from finance.services import summary_service

_BUDGET_NOT_FOUND = "Budget not found."
_CATEGORY_NOT_FOUND = "Category not found."
_DUPLICATE_SCOPE = "A budget already exists for that period and category."


@dataclass(frozen=True)
class BudgetStatusReport:
    """Budget utilization and optional savings progress for one budget (BR-10, BR-11)."""

    budget: Budget
    spent: Decimal
    evaluation: BudgetEvaluation
    savings_progress_pct: Decimal | None


def _validate_period_type(period_type: PeriodType) -> PeriodType:
    try:
        return PeriodType(period_type)
    except ValueError:
        raise ValidationError("Choose a weekly or monthly budget.", "period_type") from None


def _parse_savings_target(savings_target: object, category_id: int | None) -> int | None:
    if savings_target is None:
        return None
    if category_id is not None:
        raise ValidationError(
            "Savings target is only allowed on overall budgets.", "savings_target"
        )
    if isinstance(savings_target, bool) or not isinstance(
        savings_target, (int, str, Decimal, float)
    ):
        raise ValidationError("Enter a numeric savings target.", "savings_target")
    try:
        amount = (
            Decimal(str(savings_target))
            if isinstance(savings_target, float)
            else Decimal(savings_target)
        )
    except InvalidOperation:
        raise ValidationError("Enter a numeric savings target.", "savings_target") from None
    if not amount.is_finite() or not Decimal("0") <= amount <= MAX_AMOUNT:
        raise ValidationError(
            "Savings target must be zero or positive and at most 999,999,999.99.",
            "savings_target",
        )
    if amount.as_tuple().exponent < -2:
        raise ValidationError("Use at most two decimal places.", "savings_target")
    return to_minor(amount)


def _validate_expense_category(ctx: AuthContext, conn: Connection, category_id: int | None) -> None:
    if category_id is None:
        return
    with database_operation():
        category = category_repo.get(conn, ctx.user_id, category_id)
    if category is None:
        raise NotFoundError(_CATEGORY_NOT_FOUND)
    if category.kind != TxnType.EXPENSE:
        raise ValidationError("Category budgets only support expense categories.", "category_id")


def _validate_budget_fields(
    ctx: AuthContext,
    conn: Connection,
    period_type: PeriodType,
    date: calendar_date | str,
    allocated: object,
    category_id: int | None,
    savings_target: object,
) -> tuple[PeriodType, calendar_date, int, int | None]:
    valid_type = _validate_period_type(period_type)
    period_start = budget_period_start(valid_type, date)
    allocated_minor = to_minor(parse_amount(allocated))
    target_minor = _parse_savings_target(savings_target, category_id)
    _validate_expense_category(ctx, conn, category_id)
    return valid_type, period_start, allocated_minor, target_minor


def create_budget(
    ctx: AuthContext,
    conn: Connection,
    period_type: PeriodType,
    date: calendar_date | str,
    allocated: object,
    category_id: int | None = None,
    savings_target: object | None = None,
    *,
    now: datetime | None = None,
) -> Budget:
    """Create a normalized budget for the authenticated owner (FR-05, BR-09, BR-06)."""
    valid_type, period_start, allocated_minor, target_minor = _validate_budget_fields(
        ctx, conn, period_type, date, allocated, category_id, savings_target
    )
    instant = clock.now_utc() if now is None else now
    with database_operation(unique_conflict=_DUPLICATE_SCOPE):
        return budget_repo.create(
            conn,
            ctx.user_id,
            valid_type,
            period_start,
            category_id,
            allocated_minor,
            target_minor,
            instant,
        )


def get_budget(ctx: AuthContext, conn: Connection, budget_id: int) -> Budget:
    """Return one owned budget or raise NotFoundError for missing or foreign IDs (BR-06)."""
    with database_operation():
        budget = budget_repo.get(conn, ctx.user_id, budget_id)
    if budget is None:
        raise NotFoundError(_BUDGET_NOT_FOUND)
    return budget


def list_budgets(
    ctx: AuthContext,
    conn: Connection,
    period_type: PeriodType | None = None,
    date: calendar_date | str | None = None,
) -> list[Budget]:
    """List owned budgets, optionally filtered by period type and normalized date (FR-05, BR-06)."""
    valid_type = _validate_period_type(period_type) if period_type is not None else None
    period_start: calendar_date | None = None
    if date is not None:
        period_start = (
            budget_period_start(valid_type, date) if valid_type is not None else parse_date(date)
        )
    with database_operation():
        return budget_repo.list_for_user(
            conn, ctx.user_id, period_type=valid_type, period_start=period_start
        )


def update_budget(
    ctx: AuthContext,
    conn: Connection,
    budget_id: int,
    period_type: PeriodType,
    date: calendar_date | str,
    allocated: object,
    category_id: int | None = None,
    savings_target: object | None = None,
    *,
    now: datetime | None = None,
) -> Budget:
    """Update an owned budget while leaving rows untouched on rejected inputs (FR-05, BR-06)."""
    get_budget(ctx, conn, budget_id)
    valid_type, period_start, allocated_minor, target_minor = _validate_budget_fields(
        ctx, conn, period_type, date, allocated, category_id, savings_target
    )
    instant = clock.now_utc() if now is None else now
    with database_operation(unique_conflict=_DUPLICATE_SCOPE):
        updated = budget_repo.update(
            conn,
            ctx.user_id,
            budget_id,
            valid_type,
            period_start,
            category_id,
            allocated_minor,
            target_minor,
            instant,
        )
    if updated == 0:
        raise NotFoundError(_BUDGET_NOT_FOUND)
    return get_budget(ctx, conn, budget_id)


def delete_budget(ctx: AuthContext, conn: Connection, budget_id: int) -> None:
    """Delete an owned budget or raise NotFoundError for missing or foreign IDs (BR-06)."""
    with database_operation():
        deleted = budget_repo.delete(conn, ctx.user_id, budget_id)
    if deleted == 0:
        raise NotFoundError(_BUDGET_NOT_FOUND)


def get_budget_status(
    ctx: AuthContext,
    conn: Connection,
    period_type: PeriodType,
    date: calendar_date | str,
) -> list[BudgetStatusReport]:
    """Evaluate owned budgets against expense and savings totals for a selected period (FR-07)."""
    valid_type = _validate_period_type(period_type)
    selected_date = parse_date(date)
    period = (
        month_period(selected_date)
        if valid_type == PeriodType.MONTHLY
        else week_period(selected_date)
    )
    budgets = list_budgets(ctx, conn, valid_type, selected_date)
    if not budgets:
        return []
    with database_operation():
        expenses = transaction_repo.list_for_user(
            conn,
            ctx.user_id,
            start=period.start,
            end=period.end,
            txn_type=TxnType.EXPENSE,
        )
    total_spent = sum((txn.amount_minor for txn in expenses), 0)
    savings = summary_service.get_summary(ctx, conn, period).savings
    spent_by_category: dict[int, int] = {}
    for txn in expenses:
        spent_by_category[txn.category_id] = (
            spent_by_category.get(txn.category_id, 0) + txn.amount_minor
        )
    statuses: list[BudgetStatusReport] = []
    for budget in budgets:
        spent_minor = (
            total_spent
            if budget.category_id is None
            else spent_by_category.get(budget.category_id, 0)
        )
        spent = from_minor(spent_minor)
        evaluation = evaluate_budget(from_minor(budget.allocated_minor), spent)
        target = (
            from_minor(budget.savings_target_minor)
            if budget.savings_target_minor is not None
            else None
        )
        progress = savings_progress(savings, target)
        statuses.append(BudgetStatusReport(budget, spent, evaluation, progress))
    return statuses
