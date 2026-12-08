"""Budget persistence (PRD §4)."""

import sqlite3
from datetime import date, datetime

from finance.models.enums import PeriodType
from finance.models.records import Budget
from finance.repositories.timestamps import utc_text


def _record(row: sqlite3.Row) -> Budget:
    return Budget(
        id=row["id"],
        user_id=row["user_id"],
        period_type=PeriodType(row["period_type"]),
        period_start=date.fromisoformat(row["period_start"]),
        category_id=row["category_id"],
        allocated_minor=row["allocated_minor"],
        savings_target_minor=row["savings_target_minor"],
        created_at=datetime.fromisoformat(row["created_at"]),
        updated_at=datetime.fromisoformat(row["updated_at"]),
    )


def create(
    conn: sqlite3.Connection,
    user_id: int,
    period_type: PeriodType,
    period_start: date,
    category_id: int | None,
    allocated_minor: int,
    savings_target_minor: int | None,
    created_at: datetime,
) -> Budget:
    """Insert a budget and return its persisted fields."""
    row = conn.execute(
        """INSERT INTO budgets
           (user_id, period_type, period_start, category_id, allocated_minor, savings_target_minor,
             created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?) RETURNING *""",
        (
            user_id,
            period_type,
            period_start.isoformat(),
            category_id,
            allocated_minor,
            savings_target_minor,
            utc_text(created_at),
            utc_text(created_at),
        ),
    ).fetchone()
    return _record(row)


def get(conn: sqlite3.Connection, user_id: int, budget_id: int) -> Budget | None:
    """Look up one budget by its owner and id."""
    row = conn.execute(
        "SELECT * FROM budgets WHERE user_id = ? AND id = ?",
        (
            user_id,
            budget_id,
        ),
    ).fetchone()
    return _record(row) if row is not None else None


def update(
    conn: sqlite3.Connection,
    user_id: int,
    budget_id: int,
    period_type: PeriodType,
    period_start: date,
    category_id: int | None,
    allocated_minor: int,
    savings_target_minor: int | None,
    updated_at: datetime,
) -> int:
    """Update the owner's budget and return the affected row count (BR-06)."""
    return conn.execute(
        """UPDATE budgets
           SET period_type = ?,
               period_start = ?,
               category_id = ?,
               allocated_minor = ?,
               savings_target_minor = ?,
               updated_at = ?
           WHERE user_id = ? AND id = ?""",
        (
            period_type,
            period_start.isoformat(),
            category_id,
            allocated_minor,
            savings_target_minor,
            utc_text(updated_at),
            user_id,
            budget_id,
        ),
    ).rowcount


def delete(conn: sqlite3.Connection, user_id: int, budget_id: int) -> int:
    """Delete the owner's budget and return the affected row count (BR-06)."""
    return conn.execute(
        "DELETE FROM budgets WHERE user_id = ? AND id = ?",
        (
            user_id,
            budget_id,
        ),
    ).rowcount


def list_for_user(
    conn: sqlite3.Connection,
    user_id: int,
    *,
    period_type: PeriodType | None = None,
    period_start: date | None = None,
) -> list[Budget]:
    """List the owner's budgets, optionally filtering by type and start (BR-06)."""
    rows = conn.execute(
        """SELECT * FROM budgets WHERE user_id = :owner
           AND (:kind IS NULL OR period_type = :kind)
           AND (:start IS NULL OR period_start = :start)
           ORDER BY period_start DESC, id DESC""",
        {
            "owner": user_id,
            "kind": period_type,
            "start": period_start.isoformat() if period_start else None,
        },
    )
    return [_record(row) for row in rows]
