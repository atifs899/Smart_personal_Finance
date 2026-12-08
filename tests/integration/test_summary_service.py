import sqlite3
from datetime import date, datetime
from decimal import Decimal

import pytest

from finance.config import Settings
from finance.domain.periods import custom_period, day_period, month_period
from finance.domain.summary_calc import Summary
from finance.models.enums import TxnType
from finance.security.authorization import AuthContext
from finance.services.auth_service import authenticate, login, register
from finance.services.category_service import list_categories
from finance.services.summary_service import get_summary
from finance.services.transaction_service import (
    create_transaction,
    delete_transaction,
    update_transaction,
)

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


def test_summary_service_empty_period_returns_zeros(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Return zero totals and None savings_rate when no transactions fall in the period."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    result = get_summary(ctx, conn, month_period(date(2026, 1, 15)))
    assert result == Summary(
        total_income=Decimal("0.00"),
        total_expense=Decimal("0.00"),
        net_balance=Decimal("0.00"),
        savings=Decimal("0.00"),
        savings_rate=None,
    )


def test_summary_service_income_only_expense_only_and_mixed(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Compute exact summaries for income-only, expense-only, and mixed periods (BR-08)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    salary_id = _category_id(ctx, conn, "Salary")
    food_id = _category_id(ctx, conn, "Food")
    today = date(2026, 3, 15)

    create_transaction(
        ctx, conn, salary_id, TxnType.INCOME, "1000.00", date(2026, 1, 10), today=today, now=stamp
    )
    create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "250.00", date(2026, 1, 20), today=today, now=stamp
    )
    create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "400.00", date(2026, 2, 5), today=today, now=stamp
    )

    income_only = get_summary(ctx, conn, day_period(date(2026, 1, 10)))
    assert income_only == Summary(
        Decimal("1000.00"), Decimal("0.00"), Decimal("1000.00"), Decimal("1000.00"), Decimal("1")
    )

    expense_only = get_summary(ctx, conn, day_period(date(2026, 2, 5)))
    assert expense_only == Summary(
        Decimal("0.00"), Decimal("400.00"), Decimal("-400.00"), Decimal("0.00"), None
    )

    mixed = get_summary(ctx, conn, month_period(date(2026, 1, 1)))
    assert mixed == Summary(
        Decimal("1000.00"), Decimal("250.00"), Decimal("750.00"), Decimal("750.00"), Decimal("0.75")
    )

    negative_net = get_summary(ctx, conn, custom_period(date(2026, 1, 15), date(2026, 2, 5)))
    assert negative_net == Summary(
        Decimal("0.00"), Decimal("650.00"), Decimal("-650.00"), Decimal("0.00"), None
    )


def test_summary_service_period_endpoints_inclusive(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Count first and last day of period while excluding day before and day after (BR-07)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    salary_id = _category_id(ctx, conn, "Salary")
    food_id = _category_id(ctx, conn, "Food")
    today = date(2026, 3, 1)

    create_transaction(
        ctx, conn, salary_id, TxnType.INCOME, "900.00", date(2025, 12, 31), today=today, now=stamp
    )
    create_transaction(
        ctx, conn, salary_id, TxnType.INCOME, "100.00", date(2026, 1, 1), today=today, now=stamp
    )
    create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "40.00", date(2026, 1, 31), today=today, now=stamp
    )
    create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "500.00", date(2026, 2, 1), today=today, now=stamp
    )

    january = get_summary(ctx, conn, month_period(date(2026, 1, 15)))
    assert january == Summary(
        Decimal("100.00"), Decimal("40.00"), Decimal("60.00"), Decimal("60.00"), Decimal("0.6")
    )


def test_summary_service_isolated_per_user(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """User B's transactions never affect User A's summary (BR-06)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    food_a = _category_id(ctx_a, conn, "Food")
    salary_b = _category_id(ctx_b, conn, "Salary")
    food_b = _category_id(ctx_b, conn, "Food")
    today = date(2026, 2, 1)

    create_transaction(
        ctx_a, conn, food_a, TxnType.EXPENSE, "50.00", date(2026, 1, 10), today=today, now=stamp
    )
    create_transaction(
        ctx_b, conn, salary_b, TxnType.INCOME, "5000.00", date(2026, 1, 10), today=today, now=stamp
    )
    create_transaction(
        ctx_b, conn, food_b, TxnType.EXPENSE, "999.00", date(2026, 1, 10), today=today, now=stamp
    )

    summary_a = get_summary(ctx_a, conn, month_period(date(2026, 1, 1)))
    assert summary_a == Summary(
        Decimal("0.00"), Decimal("50.00"), Decimal("-50.00"), Decimal("0.00"), None
    )


def test_summary_service_reflects_edits_and_deletions_immediately(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Derive summary dynamically from persisted rows on every call (FR-06)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    salary_id = _category_id(ctx, conn, "Salary")
    food_id = _category_id(ctx, conn, "Food")
    today = date(2026, 1, 20)
    period = month_period(today)

    income = create_transaction(
        ctx, conn, salary_id, TxnType.INCOME, "500.00", date(2026, 1, 5), today=today, now=stamp
    )
    expense = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "100.00", date(2026, 1, 6), today=today, now=stamp
    )
    assert get_summary(ctx, conn, period).net_balance == Decimal("400.00")

    update_transaction(
        ctx,
        conn,
        expense.id,
        food_id,
        TxnType.EXPENSE,
        "200.00",
        date(2026, 1, 6),
        today=today,
        now=stamp,
    )
    assert get_summary(ctx, conn, period) == Summary(
        Decimal("500.00"), Decimal("200.00"), Decimal("300.00"), Decimal("300.00"), Decimal("0.6")
    )

    delete_transaction(ctx, conn, income.id)
    assert get_summary(ctx, conn, period) == Summary(
        Decimal("0.00"), Decimal("200.00"), Decimal("-200.00"), Decimal("0.00"), None
    )
