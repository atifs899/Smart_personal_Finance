import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from finance.config import Settings
from finance.errors import ConflictError, NotFoundError, ValidationError
from finance.models.enums import PeriodType, TxnType
from finance.security.authorization import AuthContext
from finance.services.auth_service import authenticate, login, register
from finance.services.budget_service import (
    create_budget,
    delete_budget,
    get_budget,
    get_budget_status,
    list_budgets,
    update_budget,
)
from finance.services.category_service import list_categories
from finance.services.transaction_service import create_transaction

pytestmark = pytest.mark.integration
PASSWORD = "Fictional42"


def _auth_context(
    conn: sqlite3.Connection, settings: Settings, username: str, stamp: datetime
) -> AuthContext:
    register(conn, settings, username, f"{username.lower()}@example.test", PASSWORD, now=stamp)
    token, _ = login(conn, settings, username, PASSWORD, now=stamp)
    return authenticate(conn, settings, token, now=stamp)


def _category_id(ctx: AuthContext, conn: sqlite3.Connection, name: str) -> int:
    for item in list_categories(ctx, conn):
        if item.name == name:
            return item.id
    raise AssertionError(f"Missing default category {name!r}")


def test_budget_service_normalizes_weekly_and_monthly_dates(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Normalize weekly dates to Monday and monthly dates to day 1 (BR-09)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")

    weekly = create_budget(
        ctx, conn, PeriodType.WEEKLY, date(2026, 1, 7), "300.00", category_id=food_id, now=stamp
    )
    monthly = create_budget(
        ctx, conn, PeriodType.MONTHLY, date(2026, 2, 28), "1200.00", savings_target="0", now=stamp
    )

    assert weekly.period_start == date(2026, 1, 5)
    assert monthly.period_start == date(2026, 2, 1)
    assert monthly.savings_target_minor == 0


def test_budget_service_duplicate_scope_raises_conflict_per_user(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Reject duplicate (period_type, normalized start, category) within one user (BR-09)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    food_a = _category_id(ctx_a, conn, "Food")

    overall = create_budget(
        ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 10), "1000.00", now=stamp
    )
    with pytest.raises(ConflictError):
        create_budget(ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 25), "1500.00", now=stamp)

    create_budget(
        ctx_a, conn, PeriodType.WEEKLY, date(2026, 1, 5), "200.00", category_id=food_a, now=stamp
    )
    with pytest.raises(ConflictError):
        create_budget(
            ctx_a,
            conn,
            PeriodType.WEEKLY,
            date(2026, 1, 11),
            "250.00",
            category_id=food_a,
            now=stamp,
        )

    other_month = create_budget(
        ctx_a, conn, PeriodType.MONTHLY, date(2026, 2, 1), "900.00", now=stamp
    )
    with pytest.raises(ConflictError):
        update_budget(
            ctx_a, conn, other_month.id, PeriodType.MONTHLY, date(2026, 1, 15), "900.00", now=stamp
        )
    assert get_budget(ctx_a, conn, overall.id) == overall

    # Another user may create the identical period scope.
    other_user = create_budget(
        ctx_b, conn, PeriodType.MONTHLY, date(2026, 1, 10), "1000.00", now=stamp
    )
    assert other_user.user_id == ctx_b.user_id


def test_budget_service_rejects_income_and_foreign_categories(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Reject INCOME categories and raise NotFoundError for foreign or missing categories."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    salary_a = _category_id(ctx_a, conn, "Salary")
    food_a = _category_id(ctx_a, conn, "Food")

    with pytest.raises(ValidationError) as income_err:
        create_budget(
            ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 1), "500.00", category_id=salary_a
        )
    assert income_err.value.field == "category_id"

    with pytest.raises(NotFoundError) as foreign_err:
        create_budget(
            ctx_b, conn, PeriodType.MONTHLY, date(2026, 1, 1), "500.00", category_id=food_a
        )
    with pytest.raises(NotFoundError) as missing_err:
        create_budget(ctx_b, conn, PeriodType.MONTHLY, date(2026, 1, 1), "500.00", category_id=-1)
    assert str(foreign_err.value) == str(missing_err.value)


@pytest.mark.parametrize("bad_target", ["100.00", "0"])
def test_budget_service_rejects_savings_target_on_category_budget(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, bad_target: str
) -> None:
    """Disallow savings targets when category_id is set (BR-09)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")

    with pytest.raises(ValidationError) as err:
        create_budget(
            ctx,
            conn,
            PeriodType.MONTHLY,
            date(2026, 1, 1),
            "500.00",
            category_id=food_id,
            savings_target=bad_target,
            now=stamp,
        )
    assert err.value.field == "savings_target"


@pytest.mark.parametrize("bad_allocated", [0, -1, "-0.01"])
def test_budget_service_rejects_non_positive_allocated(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, bad_allocated: object
) -> None:
    """Reject allocated <= 0 on create and update (BR-01, BR-09)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)

    with pytest.raises(ValidationError) as create_err:
        create_budget(ctx, conn, PeriodType.MONTHLY, date(2026, 1, 1), bad_allocated, now=stamp)
    assert create_err.value.field == "amount"

    created = create_budget(ctx, conn, PeriodType.MONTHLY, date(2026, 1, 1), "500.00", now=stamp)
    with pytest.raises(ValidationError) as update_err:
        update_budget(
            ctx, conn, created.id, PeriodType.MONTHLY, date(2026, 1, 1), bad_allocated, now=stamp
        )
    assert update_err.value.field == "amount"
    assert get_budget(ctx, conn, created.id) == created


def test_budget_service_crud_round_trip_and_filtering(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Create, get, filter, update (advancing updated_at only), and delete a budget (FR-05)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")

    overall = create_budget(
        ctx,
        conn,
        PeriodType.MONTHLY,
        date(2026, 1, 15),
        "2000.00",
        savings_target="400.00",
        now=stamp,
    )
    weekly = create_budget(
        ctx, conn, PeriodType.WEEKLY, date(2026, 1, 7), "250.00", category_id=food_id, now=stamp
    )
    assert get_budget(ctx, conn, overall.id) == overall
    assert list_budgets(ctx, conn) == [weekly, overall]
    assert list_budgets(ctx, conn, period_type=PeriodType.MONTHLY) == [overall]
    assert list_budgets(ctx, conn, period_type=PeriodType.WEEKLY, date=date(2026, 1, 9)) == [weekly]

    later = stamp + timedelta(hours=4)
    updated = update_budget(
        ctx,
        conn,
        overall.id,
        PeriodType.MONTHLY,
        date(2026, 1, 20),
        "2500.00",
        savings_target="500.00",
        now=later,
    )
    assert (
        updated.period_start,
        updated.allocated_minor,
        updated.savings_target_minor,
        updated.created_at,
        updated.updated_at,
    ) == (date(2026, 1, 1), 250000, 50000, stamp, later)

    delete_budget(ctx, conn, overall.id)
    with pytest.raises(NotFoundError):
        get_budget(ctx, conn, overall.id)


def test_budget_service_cross_user_isolation(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """User B cannot get, update, or delete User A's budget (identical NotFoundError)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    budget_a = create_budget(
        ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 1), "1000.00", now=stamp
    )
    missing_id = -1

    for action in (
        lambda target: get_budget(ctx_b, conn, target),
        lambda target: update_budget(
            ctx_b, conn, target, PeriodType.MONTHLY, date(2026, 1, 1), "1.00", now=stamp
        ),
        lambda target: delete_budget(ctx_b, conn, target),
    ):
        with pytest.raises(NotFoundError) as foreign_err:
            action(budget_a.id)
        with pytest.raises(NotFoundError) as missing_err:
            action(missing_id)
        assert str(foreign_err.value) == str(missing_err.value)

    assert get_budget(ctx_a, conn, budget_a.id) == budget_a


def test_budget_status_uses_owned_expenses_and_savings(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Budget status reports period utilization, savings progress and owner scope (BR-10, BR-11)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    categories = list_categories(ctx_a, conn)
    food_id = next(item.id for item in categories if item.name == "Food")
    salary_id = next(item.id for item in categories if item.name == "Salary")
    overall = create_budget(
        ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 15), "100.00", savings_target="20.00"
    )
    food = create_budget(
        ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 15), "100.00", category_id=food_id
    )
    create_transaction(ctx_a, conn, food_id, TxnType.EXPENSE, "80.00", date(2026, 1, 10))
    create_transaction(ctx_a, conn, salary_id, TxnType.INCOME, "90.00", date(2026, 1, 10))

    statuses = get_budget_status(ctx_a, conn, PeriodType.MONTHLY, date(2026, 1, 10))
    assert [item.budget.id for item in statuses] == [food.id, overall.id]
    assert statuses[0].spent == Decimal("80.00")
    assert statuses[0].evaluation.status.value == "WARNING"
    assert statuses[1].spent == Decimal("80.00")
    assert statuses[1].savings_progress_pct == Decimal("50.00")
    assert get_budget_status(ctx_b, conn, PeriodType.MONTHLY, date(2026, 1, 10)) == []
