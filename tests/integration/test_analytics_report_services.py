"""Owner-scoped analytics and CSV export tests (BR-12, BR-13)."""

import csv
import sqlite3
from datetime import date, datetime
from io import StringIO

import pytest

from finance.config import Settings
from finance.domain.periods import Period
from finance.models.enums import TxnType
from finance.security.authorization import AuthContext
from finance.services.analytics_service import get_category_breakdown, get_monthly_trend
from finance.services.auth_service import authenticate, login, register
from finance.services.category_service import list_categories
from finance.services.report_service import export_transactions_csv
from finance.services.transaction_service import create_transaction

pytestmark = pytest.mark.integration
PASSWORD = "Fictional42"


def _context(
    conn: sqlite3.Connection, settings: Settings, username: str, stamp: datetime
) -> AuthContext:
    """Create and authenticate a user for this integration test."""
    register(conn, settings, username, f"{username.lower()}@example.test", PASSWORD, now=stamp)
    token, _ = login(conn, settings, username, PASSWORD, now=stamp)
    return authenticate(conn, settings, token, now=stamp)


def test_analytics_and_export_only_include_authenticated_owner(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Category/month totals and CSV contain only the current owner's transactions."""
    owner = _context(conn, settings, "Ayesha", stamp)
    other = _context(conn, settings, "Bilal", stamp)
    owner_categories = list_categories(owner, conn)
    other_categories = list_categories(other, conn)
    food = next(item for item in owner_categories if item.name == "Food")
    salary = next(item for item in owner_categories if item.name == "Salary")
    other_food = next(item for item in other_categories if item.name == "Food")
    create_transaction(owner, conn, food.id, TxnType.EXPENSE, "25.50", date(2026, 1, 10))
    create_transaction(owner, conn, salary.id, TxnType.INCOME, "100.00", date(2026, 1, 12))
    create_transaction(
        other, conn, other_food.id, TxnType.EXPENSE, "999.00", date(2026, 1, 11), "private"
    )
    period = Period(date(2026, 1, 1), date(2026, 2, 28))

    breakdown = get_category_breakdown(owner, conn, period)
    trend = get_monthly_trend(owner, conn, period)
    exported = export_transactions_csv(owner, conn, period, "PKR")
    rows = list(csv.reader(StringIO(exported)))

    assert [(item.category.name, item.amount_minor) for item in breakdown] == [("Food", 2550)]
    assert [(item.month, item.income_minor, item.expense_minor) for item in trend] == [
        ("2026-01", 10000, 2550)
    ]
    assert len(rows) == 3
    assert {tuple(row[2:]) for row in rows[1:]} == {
        ("Food", "25.50", "PKR", ""),
        ("Salary", "100.00", "PKR", ""),
    }
    assert "private" not in exported and "999.00" not in exported
