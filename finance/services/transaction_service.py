"""Authenticated transaction management (FR-03)."""

from datetime import date, datetime
from sqlite3 import Connection

from finance import clock
from finance.db.errors import database_operation
from finance.domain.money import parse_amount, to_minor
from finance.domain.periods import transaction_date
from finance.errors import NotFoundError, ValidationError
from finance.models.enums import TxnType
from finance.models.records import Category, Transaction
from finance.repositories import category_repo, transaction_repo
from finance.security.authorization import AuthContext

_TXN_NOT_FOUND = "Transaction not found."
_CATEGORY_NOT_FOUND = "Category not found."


def _validate_type(txn_type: TxnType) -> TxnType:
    try:
        return TxnType(txn_type)
    except ValueError:
        raise ValidationError("Choose an income or expense transaction type.", "type") from None


def _validate_description(description: str | None) -> str | None:
    if description is None:
        return None
    if not isinstance(description, str) or len(description) > 200:
        raise ValidationError("Description must be at most 200 characters.", "description")
    return description


def _owned_category(ctx: AuthContext, conn: Connection, category_id: int) -> Category:
    with database_operation():
        category = category_repo.get(conn, ctx.user_id, category_id)
    if category is None:
        raise NotFoundError(_CATEGORY_NOT_FOUND)
    return category


def _validate_inputs(
    txn_type: TxnType,
    amount: object,
    txn_date: str | date,
    description: str | None,
    today: date | None,
) -> tuple[TxnType, int, date, str | None]:
    valid_type = _validate_type(txn_type)
    amount_minor = to_minor(parse_amount(amount))
    valid_date = transaction_date(txn_date, today=today)
    valid_description = _validate_description(description)
    return valid_type, amount_minor, valid_date, valid_description


def create_transaction(
    ctx: AuthContext,
    conn: Connection,
    category_id: int,
    txn_type: TxnType,
    amount: object,
    txn_date: str | date,
    description: str | None = None,
    *,
    today: date | None = None,
    now: datetime | None = None,
) -> Transaction:
    """Validate and record a transaction for the authenticated owner (FR-03, BR-01..03, BR-06)."""
    valid_type, amount_minor, valid_date, valid_description = _validate_inputs(
        txn_type, amount, txn_date, description, today
    )
    category = _owned_category(ctx, conn, category_id)
    if category.kind != valid_type:
        raise ValidationError("Transaction type must match the category kind.", "type")
    instant = clock.now_utc() if now is None else now
    with database_operation():
        return transaction_repo.create(
            conn,
            ctx.user_id,
            category.id,
            valid_type,
            amount_minor,
            valid_date,
            valid_description,
            instant,
        )


def get_transaction(ctx: AuthContext, conn: Connection, txn_id: int) -> Transaction:
    """Return one owned transaction or raise NotFoundError for missing or foreign IDs (BR-06)."""
    with database_operation():
        txn = transaction_repo.get(conn, ctx.user_id, txn_id)
    if txn is None:
        raise NotFoundError(_TXN_NOT_FOUND)
    return txn


def update_transaction(
    ctx: AuthContext,
    conn: Connection,
    txn_id: int,
    category_id: int,
    txn_type: TxnType,
    amount: object,
    txn_date: str | date,
    description: str | None = None,
    *,
    today: date | None = None,
    now: datetime | None = None,
) -> Transaction:
    """Update an owned transaction without modifying rows on rejected inputs (FR-03, BR-06)."""
    valid_type, amount_minor, valid_date, valid_description = _validate_inputs(
        txn_type, amount, txn_date, description, today
    )
    get_transaction(ctx, conn, txn_id)
    category = _owned_category(ctx, conn, category_id)
    if category.kind != valid_type:
        raise ValidationError("Transaction type must match the category kind.", "type")
    instant = clock.now_utc() if now is None else now
    with database_operation():
        updated = transaction_repo.update(
            conn,
            ctx.user_id,
            txn_id,
            category.id,
            valid_type,
            amount_minor,
            valid_date,
            valid_description,
            instant,
        )
    if updated == 0:
        raise NotFoundError(_TXN_NOT_FOUND)
    return get_transaction(ctx, conn, txn_id)


def delete_transaction(ctx: AuthContext, conn: Connection, txn_id: int) -> None:
    """Delete an owned transaction or raise NotFoundError for missing or foreign IDs (BR-06)."""
    with database_operation():
        deleted = transaction_repo.delete(conn, ctx.user_id, txn_id)
    if deleted == 0:
        raise NotFoundError(_TXN_NOT_FOUND)
