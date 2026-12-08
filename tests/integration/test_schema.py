import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from finance.db.connection import get_connection, transaction
from finance.db.init_db import init_db

pytestmark = pytest.mark.integration

USER = "INSERT INTO users(username,email,password_hash,created_at) VALUES (?,?,?,?)"
CATEGORY = "INSERT INTO categories(user_id,name,kind,created_at) VALUES (?,?,?,?)"
TXN = """INSERT INTO transactions
    (user_id,category_id,type,amount_minor,txn_date,created_at,updated_at)
    VALUES (?,?,'EXPENSE',?,'2026-01-01','t','t')"""
BUDGET = """INSERT INTO budgets
    (user_id,category_id,period_type,period_start,allocated_minor,savings_target_minor,
     created_at,updated_at) VALUES (?,?,'MONTHLY','2026-01-01',?,?,'t','t')"""


@pytest.fixture
def owners(conn: sqlite3.Connection) -> None:
    """Create two owners and a category belonging to the first."""
    conn.executemany(
        USER,
        [("one", "one@example.test", "fixture", "t"), ("two", "two@example.test", "fixture", "t")],
    )
    conn.execute(CATEGORY, (1, "Food", "EXPENSE", "t"))


def test_schema_repeat_init_preserves_rows(
    conn: sqlite3.Connection, owners: None, tmp_db_path: Path
) -> None:
    """Both connections enforce foreign keys and repeated setup preserves data."""
    init_db(tmp_db_path)
    with closing(get_connection(tmp_db_path)) as other:
        for db in (conn, other):
            assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            assert db.execute("SELECT count(*) FROM users").fetchone()[0] == 2
    names = {row["name"] for row in conn.execute("SELECT name FROM sqlite_master")}
    assert {
        "users",
        "categories",
        "transactions",
        "budgets",
        "idx_txn_user_date",
        "idx_txn_user_category",
        "uq_budget_scope",
    } <= names


def test_transaction_failure_rolls_back(conn: sqlite3.Connection, tmp_db_path: Path) -> None:
    """A second connection sees only the complete successful transaction."""
    with transaction(conn):
        conn.execute(USER, ("one", "one@example.test", "fixture", "t"))
    with pytest.raises(sqlite3.IntegrityError), transaction(conn):
        conn.execute(CATEGORY, (1, "Food", "EXPENSE", "t"))
        conn.execute(CATEGORY, (1, "food", "EXPENSE", "t"))
    with closing(get_connection(tmp_db_path)) as other:
        assert other.execute("SELECT count(*) FROM users").fetchone()[0] == 1
        assert other.execute("SELECT count(*) FROM categories").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("sql", "params"),
    [
        (TXN, (2, 1, 100)),
        (BUDGET, (2, 1, 100, None)),
        (TXN, (1, 1, 0)),
        (TXN, (1, 1, -1)),
        (BUDGET, (1, None, 0, None)),
        (BUDGET, (1, None, -1, None)),
        (BUDGET, (1, None, 100, -1)),
        (BUDGET, (1, 1, 100, 0)),
        (CATEGORY, (1, "FOOD", "EXPENSE", "t")),
    ],
)
def test_schema_invalid_row_rejected(
    conn: sqlite3.Connection, owners: None, sql: str, params: tuple
) -> None:
    """Enforce composite ownership, uniqueness and amount constraints in SQLite."""
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(sql, params)


@pytest.mark.parametrize("category_id", [None, 1])
def test_budget_duplicate_scope_rejected(
    conn: sqlite3.Connection, owners: None, category_id: int | None
) -> None:
    """Each overall or category scope can be allocated once (BR-09)."""
    args = (1, category_id, 100, None)
    conn.execute(BUDGET, args)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(BUDGET, args)


@pytest.mark.parametrize(("sql", "params"), [(TXN, (1, 1, 100)), (BUDGET, (1, 1, 100, None))])
def test_category_in_use_delete_restricted(
    conn: sqlite3.Connection, owners: None, sql: str, params: tuple
) -> None:
    """A transaction or budget keeps its category alive."""
    conn.execute(sql, params)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM categories WHERE id = ? AND user_id = ?", (1, 1))
