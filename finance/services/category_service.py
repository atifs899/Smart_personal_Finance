"""Authenticated category reads (FR-04)."""

from sqlite3 import Connection

from finance.db.errors import database_operation
from finance.models.records import Category
from finance.repositories import category_repo
from finance.security.authorization import AuthContext


def list_categories(ctx: AuthContext, conn: Connection) -> list[Category]:
    """Return the authenticated account's categories (BR-06)."""
    with database_operation():
        return category_repo.list_for_user(conn, ctx.user_id)
