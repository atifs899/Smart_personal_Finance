"""Connection and transaction boundaries (NFR-05)."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


def get_connection(path: str | Path) -> sqlite3.Connection:
    """Open a caller-owned connection with row names and foreign keys enabled."""
    conn = sqlite3.connect(path, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Commit all writes together or roll them back on failure (R9)."""
    conn.execute("BEGIN")
    with conn:
        yield
