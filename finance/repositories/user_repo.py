"""User persistence (PRD §4)."""

import sqlite3
from datetime import datetime

from finance.models.records import User
from finance.repositories.timestamps import utc_text


def _record(row: sqlite3.Row) -> User:
    return User(
        id=row["id"],
        username=row["username"],
        email=row["email"],
        password_hash=row["password_hash"],
        role=row["role"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def create(
    conn: sqlite3.Connection, username: str, email: str, password_hash: str, created_at: datetime
) -> User:
    """Insert a user and return its persisted fields."""
    row = conn.execute(
        """INSERT INTO users
           (username, email, password_hash, created_at)
           VALUES (?, ?, ?, ?) RETURNING *""",
        (
            username,
            email,
            password_hash,
            utc_text(created_at),
        ),
    ).fetchone()
    return _record(row)


def get(conn: sqlite3.Connection, user_id: int) -> User | None:
    """Look up one user by its id."""
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return _record(row) if row is not None else None


def get_by_username(conn: sqlite3.Connection, username: str) -> User | None:
    """Look up the case-insensitive login identity (FR-01)."""
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    return _record(row) if row is not None else None
