"""Install the SQLite schema (NFR-05)."""

from contextlib import closing
from pathlib import Path

from finance.db.connection import get_connection


def init_db(path: str | Path) -> None:
    """Install tables and indexes atomically, preserving existing rows on repeat runs."""
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with closing(get_connection(path)) as conn, conn:
        # executescript needs BEGIN inside the script to group the DDL.
        conn.executescript("BEGIN;\n" + schema)
