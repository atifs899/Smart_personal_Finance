"""Transaction persistence (PRD §4)."""

import sqlite3
from datetime import date, datetime

from finance.domain.periods import Period
from finance.models.enums import TxnType
from finance.models.records import Transaction
from finance.repositories.timestamps import utc_text


def _record(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=row["id"],
        user_id=row["user_id"],
        category_id=row["category_id"],
        type=TxnType(row["type"]),
        amount_minor=row["amount_minor"],
        txn_date=date.fromisoformat(row["txn_date"]),
        description=row["description"],
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


def create(
    conn: sqlite3.Connection,
    user_id: int,
    category_id: int,
    txn_type: TxnType,
    amount_minor: int,
    txn_date: date,
    description: str | None,
    created_at: datetime,
) -> Transaction:
    """Insert a transaction and return its persisted fields."""
    row = conn.execute(
        """INSERT INTO transactions
           (user_id, category_id, type, amount_minor, txn_date, description,
             created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING *""",
        (
            user_id,
            category_id,
            txn_type,
            amount_minor,
            txn_date.isoformat(),
            description,
            utc_text(created_at),
            utc_text(created_at),
        ),
    ).fetchone()
    return _record(row)


def get(conn: sqlite3.Connection, user_id: int, txn_id: int) -> Transaction | None:
    """Look up one transaction by its owner and id."""
    row = conn.execute(
        "SELECT * FROM transactions WHERE user_id = ? AND id = ?",
        (
            user_id,
            txn_id,
        ),
    ).fetchone()
    return _record(row) if row is not None else None


def update(
    conn: sqlite3.Connection,
    user_id: int,
    txn_id: int,
    category_id: int,
    txn_type: TxnType,
    amount_minor: int,
    txn_date: date,
    description: str | None,
    updated_at: datetime,
) -> int:
    """Update the owner's transaction and return the affected row count (BR-06)."""
    return conn.execute(
        """UPDATE transactions
           SET category_id = ?,
               type = ?,
               amount_minor = ?,
               txn_date = ?,
               description = ?,
               updated_at = ?
           WHERE user_id = ? AND id = ?""",
        (
            category_id,
            txn_type,
            amount_minor,
            txn_date.isoformat(),
            description,
            utc_text(updated_at),
            user_id,
            txn_id,
        ),
    ).rowcount


def delete(conn: sqlite3.Connection, user_id: int, txn_id: int) -> int:
    """Delete the owner's transaction and return the affected row count (BR-06)."""
    return conn.execute(
        "DELETE FROM transactions WHERE user_id = ? AND id = ?",
        (
            user_id,
            txn_id,
        ),
    ).rowcount


def list_for_user(
    conn: sqlite3.Connection,
    user_id: int,
    *,
    period: Period | None = None,
    start: date | None = None,
    end: date | None = None,
    txn_type: TxnType | None = None,
    category_id: int | None = None,
) -> list[Transaction]:
    """List matching transactions in descending date and id order (FR-03)."""
    start_date = period.start if period is not None else start
    end_date = period.end if period is not None else end
    rows = conn.execute(
        """SELECT * FROM transactions WHERE user_id = :owner
           AND (:start IS NULL OR txn_date >= :start)
           AND (:end IS NULL OR txn_date <= :end)
           AND (:kind IS NULL OR type = :kind)
           AND (:category IS NULL OR category_id = :category)
           ORDER BY txn_date DESC, id DESC""",
        {
            "owner": user_id,
            "start": start_date.isoformat() if start_date else None,
            "end": end_date.isoformat() if end_date else None,
            "kind": txn_type,
            "category": category_id,
        },
    )
    return [_record(row) for row in rows]


def sum_by_type(conn: sqlite3.Connection, user_id: int, period: Period) -> dict[TxnType, int]:
    """Sum the owner's minor units by transaction direction within inclusive bounds."""
    rows = conn.execute(
        """SELECT type, SUM(amount_minor) AS total FROM transactions
           WHERE user_id = ? AND txn_date BETWEEN ? AND ? GROUP BY type""",
        (user_id, period.start.isoformat(), period.end.isoformat()),
    )
    return {TxnType(row["type"]): row["total"] for row in rows}


def expense_by_category(conn: sqlite3.Connection, user_id: int, period: Period) -> dict[int, int]:
    """Sum the owner's expense minor units by category (BR-12)."""
    rows = conn.execute(
        """SELECT category_id, SUM(amount_minor) AS total FROM transactions
           WHERE user_id = ? AND txn_date BETWEEN ? AND ? AND type = 'EXPENSE'
           GROUP BY category_id""",
        (user_id, period.start.isoformat(), period.end.isoformat()),
    )
    return {row["category_id"]: row["total"] for row in rows}


def sums_by_month(
    conn: sqlite3.Connection, user_id: int, period: Period
) -> dict[tuple[str, TxnType], int]:
    """Sum the owner's minor units by YYYY-MM and direction (BR-12)."""
    rows = conn.execute(
        """SELECT substr(txn_date,1,7) AS month, type, SUM(amount_minor) AS total
           FROM transactions WHERE user_id = ? AND txn_date BETWEEN ? AND ?
           GROUP BY month, type ORDER BY month, type""",
        (user_id, period.start.isoformat(), period.end.isoformat()),
    )
    return {(row["month"], TxnType(row["type"])): row["total"] for row in rows}
