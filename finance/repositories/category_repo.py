"""Category persistence (PRD §4)."""

import sqlite3
from datetime import datetime

from finance.models.enums import TxnType
from finance.models.records import Category
from finance.repositories.timestamps import utc_text


def _record(row: sqlite3.Row) -> Category:
    return Category(
        id=row["id"],
        user_id=row["user_id"],
        name=row["name"],
        kind=TxnType(row["kind"]),
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def create(
    conn: sqlite3.Connection, user_id: int, name: str, kind: TxnType, created_at: datetime
) -> Category:
    """Insert a category and return its persisted fields."""
    row = conn.execute(
        """INSERT INTO categories
           (user_id, name, kind, created_at)
           VALUES (?, ?, ?, ?) RETURNING *""",
        (
            user_id,
            name,
            kind,
            utc_text(created_at),
        ),
    ).fetchone()
    return _record(row)


def get(conn: sqlite3.Connection, user_id: int, category_id: int) -> Category | None:
    """Look up one category by its owner and id."""
    row = conn.execute(
        "SELECT * FROM categories WHERE user_id = ? AND id = ?",
        (
            user_id,
            category_id,
        ),
    ).fetchone()
    return _record(row) if row is not None else None


def update(
    conn: sqlite3.Connection, user_id: int, category_id: int, name: str, kind: TxnType
) -> int:
    """Update the owner's category and return the affected row count (BR-06)."""
    return conn.execute(
        """UPDATE categories
           SET name = ?,
               kind = ?
           WHERE user_id = ? AND id = ?""",
        (
            name,
            kind,
            user_id,
            category_id,
        ),
    ).rowcount


def delete(conn: sqlite3.Connection, user_id: int, category_id: int) -> int:
    """Delete the owner's category and return the affected row count (BR-06)."""
    return conn.execute(
        "DELETE FROM categories WHERE user_id = ? AND id = ?",
        (
            user_id,
            category_id,
        ),
    ).rowcount


def list_for_user(conn: sqlite3.Connection, user_id: int) -> list[Category]:
    """List categories owned by one user (BR-06)."""
    rows = conn.execute("SELECT * FROM categories WHERE user_id = ? ORDER BY name, id", (user_id,))
    return [_record(row) for row in rows]


def is_used(conn: sqlite3.Connection, user_id: int, category_id: int) -> bool:
    """Return whether any transaction or budget owned by the user references this category."""
    row = conn.execute(
        """SELECT EXISTS(
               SELECT 1 FROM transactions WHERE user_id = ? AND category_id = ?
           ) OR EXISTS(
               SELECT 1 FROM budgets WHERE user_id = ? AND category_id = ?
           )""",
        (
            user_id,
            category_id,
            user_id,
            category_id,
        ),
    ).fetchone()
    return bool(row[0])
