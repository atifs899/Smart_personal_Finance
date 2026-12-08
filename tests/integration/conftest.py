"""Isolated SQLite connections for integration tests."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest

from finance.db.connection import get_connection
from finance.db.init_db import init_db
from finance.models.records import User
from finance.repositories import user_repo


@pytest.fixture
def conn(tmp_db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open the real schema in the current test's temporary directory."""
    init_db(tmp_db_path)
    with closing(get_connection(tmp_db_path)) as connection:
        yield connection


@pytest.fixture
def stamp() -> datetime:
    """Return a fixed timestamp for repository writes."""
    return datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def users(conn: sqlite3.Connection, stamp: datetime) -> tuple[User, User]:
    """Create two distinct owners in the isolated database."""
    first = user_repo.create(conn, "Ayesha", "ayesha@example.test", "fixture", stamp)
    second = user_repo.create(conn, "Bilal", "bilal@example.test", "fixture", stamp)
    return first, second
