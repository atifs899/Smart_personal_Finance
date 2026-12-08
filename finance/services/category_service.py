"""Authenticated category management (FR-04)."""

from datetime import datetime
from sqlite3 import Connection

from finance import clock
from finance.db.errors import database_operation
from finance.errors import ConflictError, NotFoundError, ValidationError
from finance.models.enums import TxnType
from finance.models.records import Category
from finance.repositories import category_repo
from finance.security.authorization import AuthContext

_NOT_FOUND_MESSAGE = "Category not found."
_DUPLICATE_MESSAGE = "A category with that name already exists."


def _validate_name(name: str) -> str:
    if not isinstance(name, str):
        raise ValidationError("Category name must be 1 to 40 characters.", "name")
    trimmed = name.strip()
    if not 1 <= len(trimmed) <= 40:
        raise ValidationError("Category name must be 1 to 40 characters.", "name")
    return trimmed


def _validate_kind(kind: TxnType) -> TxnType:
    try:
        return TxnType(kind)
    except ValueError:
        raise ValidationError("Choose an income or expense category kind.", "kind") from None


def list_categories(ctx: AuthContext, conn: Connection) -> list[Category]:
    """Return the authenticated account's categories (BR-06)."""
    with database_operation():
        return category_repo.list_for_user(conn, ctx.user_id)


def create_category(
    ctx: AuthContext,
    conn: Connection,
    name: str,
    kind: TxnType,
    *,
    now: datetime | None = None,
) -> Category:
    """Create a trimmed, user-unique category for the authenticated owner (BR-04, BR-06)."""
    clean_name = _validate_name(name)
    valid_kind = _validate_kind(kind)
    instant = clock.now_utc() if now is None else now
    with database_operation(unique_conflict=_DUPLICATE_MESSAGE):
        return category_repo.create(conn, ctx.user_id, clean_name, valid_kind, instant)


def get_category(ctx: AuthContext, conn: Connection, category_id: int) -> Category:
    """Return one owned category or raise NotFoundError for missing or foreign IDs (BR-06)."""
    with database_operation():
        category = category_repo.get(conn, ctx.user_id, category_id)
    if category is None:
        raise NotFoundError(_NOT_FOUND_MESSAGE)
    return category


def update_category(
    ctx: AuthContext,
    conn: Connection,
    category_id: int,
    name: str | None = None,
    kind: TxnType | None = None,
) -> Category:
    """Rename or reclassify an owned category when allowed by usage rules (BR-04, BR-06)."""
    clean_name = _validate_name(name) if name is not None else None
    valid_kind = _validate_kind(kind) if kind is not None else None
    existing = get_category(ctx, conn, category_id)
    target_name = existing.name if clean_name is None else clean_name
    target_kind = existing.kind if valid_kind is None else valid_kind
    if target_kind != existing.kind:
        with database_operation():
            in_use = category_repo.is_used(conn, ctx.user_id, category_id)
        if in_use:
            raise ConflictError("Category kind cannot change while transactions or budgets use it.")
    with database_operation(unique_conflict=_DUPLICATE_MESSAGE):
        updated = category_repo.update(conn, ctx.user_id, category_id, target_name, target_kind)
    if updated == 0:
        raise NotFoundError(_NOT_FOUND_MESSAGE)
    return get_category(ctx, conn, category_id)


def delete_category(ctx: AuthContext, conn: Connection, category_id: int) -> None:
    """Delete an unused owned category or raise ConflictError when referenced (BR-04, BR-06)."""
    get_category(ctx, conn, category_id)
    with database_operation():
        in_use = category_repo.is_used(conn, ctx.user_id, category_id)
    if in_use:
        raise ConflictError("Cannot delete a category that is in use.")
    with database_operation():
        deleted = category_repo.delete(conn, ctx.user_id, category_id)
    if deleted == 0:
        raise NotFoundError(_NOT_FOUND_MESSAGE)
