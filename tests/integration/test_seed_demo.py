"""Verify the deterministic, service-driven fictional demo dataset (PRD §10)."""

import sqlite3
import sys
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest

from finance.config import Settings
from finance.db.connection import get_connection
from finance.models.enums import PeriodType, TxnType
from finance.services import auth_service, budget_service, category_service, transaction_service
from scripts.seed_demo import DEMO_PASSWORD, PROFILES, main, seed_demo

pytestmark = pytest.mark.integration
SEED_INSTANT = date(2026, 12, 8)


def _snapshot(conn: sqlite3.Connection) -> tuple[list[tuple], ...]:
    """Capture persisted demo rows to check repeatable rebuilds."""
    queries = (
        "SELECT id, username, email, role, created_at FROM users ORDER BY id",
        "SELECT * FROM categories ORDER BY id",
        "SELECT * FROM transactions ORDER BY id",
        "SELECT * FROM budgets ORDER BY id",
    )
    return tuple([tuple(row) for row in conn.execute(query).fetchall()] for query in queries)


def test_seed_demo_twice_rebuilds_expected_dataset(
    tmp_path: Path,
    settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Seed into a temporary DB twice; verify counts, budget statuses, and credentials."""
    db_path = tmp_path / "demo.db"
    monkeypatch.setattr(sys, "argv", ["seed_demo.py", "--db-path", str(db_path)])
    main()
    first_output = capsys.readouterr().out
    assert "FICTIONAL / DEMO ONLY" in first_output
    assert "demo_ayesha" in first_output and "demo_bilal" in first_output
    assert DEMO_PASSWORD in first_output

    with closing(get_connection(db_path)) as conn:
        first_snapshot = _snapshot(conn)
    seed_demo(db_path, settings)

    with closing(get_connection(db_path)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 2
        assert _snapshot(conn) == first_snapshot
        all_statuses = set()
        weekly_budgets = []
        for profile in PROFILES:
            token, _ = auth_service.login(conn, settings, profile.username, DEMO_PASSWORD)
            ctx = auth_service.authenticate(conn, settings, token)
            transactions = transaction_service.list_transactions(ctx, conn)
            categories = category_service.list_categories(ctx, conn)
            category_by_id = {category.id: category for category in categories}
            used_expense_categories = {
                category_by_id[item.category_id].name
                for item in transactions
                if item.type == TxnType.EXPENSE
            }
            assert len(transactions) >= 40
            assert len(used_expense_categories) >= 8
            assert (
                sum(
                    1
                    for item in transactions
                    if item.category_id in category_by_id
                    and category_by_id[item.category_id].name == "Salary"
                )
                >= 4
            )
            months = {item.txn_date.strftime("%Y-%m") for item in transactions}
            assert {"2026-08", "2026-09", "2026-10", "2026-11"} <= months
            december = [item for item in transactions if item.txn_date.month == 12]
            assert len(december) >= 2
            assert all(item.txn_date <= SEED_INSTANT for item in december)
            statuses = budget_service.get_budget_status(
                ctx, conn, PeriodType.MONTHLY, date(2026, 11, 15)
            )
            all_statuses.update(item.evaluation.status for item in statuses)
            monthly_budgets = budget_service.list_budgets(
                ctx, conn, PeriodType.MONTHLY, date(2026, 11, 15)
            )
            assert any(
                item.category_id is None and item.savings_target_minor is not None
                for item in monthly_budgets
            )
            weekly_budgets.extend(
                budget_service.list_budgets(ctx, conn, period_type=PeriodType.WEEKLY)
            )

        assert {status.value for status in all_statuses} >= {"OK", "WARNING", "EXCEEDED"}
        assert weekly_budgets
