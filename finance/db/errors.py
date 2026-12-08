"""Translate database failures at the application boundary (R8)."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from finance.errors import AppError, ConflictError


@contextmanager
def database_operation(*, unique_conflict: str | None = None) -> Iterator[None]:
    """Hide SQLite details and optionally identify an expected uniqueness conflict."""
    try:
        yield
    except sqlite3.Error as error:
        if (
            unique_conflict
            and getattr(error, "sqlite_errorcode", None) == sqlite3.SQLITE_CONSTRAINT_UNIQUE
        ):
            raise ConflictError(unique_conflict) from None
        raise AppError("Could not complete the database operation.") from None
