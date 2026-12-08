"""Isolated SQLite connections for integration tests."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

import pytest

from finance.db.connection import get_connection
from finance.db.init_db import init_db


@pytest.fixture
def conn(tmp_db_path: Path) -> Iterator[sqlite3.Connection]:
    """Open the real schema in the current test's temporary directory."""
    init_db(tmp_db_path)
    with closing(get_connection(tmp_db_path)) as connection:
        yield connection
