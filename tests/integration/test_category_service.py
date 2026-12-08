import sqlite3
from datetime import date, datetime

import pytest

from finance.config import Settings
from finance.errors import ConflictError, NotFoundError, ValidationError
from finance.models.enums import PeriodType, TxnType
from finance.repositories import budget_repo, transaction_repo
from finance.security.authorization import AuthContext
from finance.services.auth_service import authenticate, login, register
from finance.services.category_service import (
    create_category,
    delete_category,
    get_category,
    list_categories,
    update_category,
)

pytestmark = pytest.mark.integration
PASSWORD = "Fictional42"


def _auth_context(
    conn: sqlite3.Connection, settings: Settings, username: str, stamp: datetime
) -> AuthContext:
    register(conn, settings, username, f"{username.lower()}@example.test", PASSWORD, now=stamp)
    token, _ = login(conn, settings, username, PASSWORD, now=stamp)
    return authenticate(conn, settings, token, now=stamp)


@pytest.mark.parametrize("raw_name", ["", "   ", "\t\n", "x" * 41, " " + ("x" * 41) + " "])
def test_category_service_invalid_name_length_raises_validation_error(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, raw_name: str
) -> None:
    """Reject empty or >40-char trimmed names on create and update (BR-04)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    with pytest.raises(ValidationError) as create_err:
        create_category(ctx, conn, raw_name, TxnType.EXPENSE, now=stamp)
    assert create_err.value.field == "name"

    created = create_category(ctx, conn, "Coffee", TxnType.EXPENSE, now=stamp)
    with pytest.raises(ValidationError) as update_err:
        update_category(ctx, conn, created.id, name=raw_name)
    assert update_err.value.field == "name"


@pytest.mark.parametrize(
    ("raw_name", "expected_name"),
    [
        ("a", "a"),
        ("  a  ", "a"),
        ("x" * 40, "x" * 40),
        (f"  {'y' * 40}  ", "y" * 40),
        ("  Coffee & Tea  ", "Coffee & Tea"),
    ],
)
def test_category_service_valid_lengths_and_trimming_succeed(
    conn: sqlite3.Connection,
    settings: Settings,
    stamp: datetime,
    raw_name: str,
    expected_name: str,
) -> None:
    """Trim surrounding whitespace and accept 1 to 40 character names (BR-04)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    created = create_category(ctx, conn, raw_name, TxnType.EXPENSE, now=stamp)
    assert created.name == expected_name
    assert created.user_id == ctx.user_id
    assert created.kind == TxnType.EXPENSE
    assert get_category(ctx, conn, created.id) == created


def test_category_service_duplicate_case_insensitive_conflict(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Enforce per-user case-insensitive uniqueness on create and update (BR-04)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)

    coffee = create_category(ctx_a, conn, "Coffee", TxnType.EXPENSE, now=stamp)
    tea = create_category(ctx_a, conn, "Tea", TxnType.EXPENSE, now=stamp)

    with pytest.raises(ConflictError):
        create_category(ctx_a, conn, "  cOfFeE ", TxnType.INCOME, now=stamp)
    with pytest.raises(ConflictError):
        update_category(ctx_a, conn, tea.id, name="COFFEE")

    # Same user may adjust letter case on the same category; another user may reuse the name.
    recased = update_category(ctx_a, conn, coffee.id, name="coffee")
    assert recased.name == "coffee"
    other = create_category(ctx_b, conn, "coffee", TxnType.EXPENSE, now=stamp)
    assert other.user_id == ctx_b.user_id


def test_category_service_rename_and_unused_kind_change_succeed(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Allow renaming and changing kind when no transaction or budget uses the category (BR-04)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    cat = create_category(ctx, conn, "Side Gig", TxnType.EXPENSE, now=stamp)

    renamed = update_category(ctx, conn, cat.id, name="  Consulting  ")
    assert (renamed.name, renamed.kind) == ("Consulting", TxnType.EXPENSE)

    retyped = update_category(ctx, conn, cat.id, kind=TxnType.INCOME)
    assert (retyped.name, retyped.kind) == ("Consulting", TxnType.INCOME)

    unchanged = update_category(ctx, conn, cat.id)
    assert unchanged == retyped


@pytest.mark.parametrize("usage", ["transaction", "budget"])
def test_category_service_used_blocks_kind_change_and_delete_but_allows_rename(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, usage: str
) -> None:
    """Block kind change and deletion when referenced by a transaction or budget (BR-04)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    cat = create_category(ctx, conn, "Groceries", TxnType.EXPENSE, now=stamp)
    if usage == "transaction":
        transaction_repo.create(
            conn, ctx.user_id, cat.id, TxnType.EXPENSE, 1500, date(2026, 1, 5), None, stamp
        )
    else:
        budget_repo.create(
            conn, ctx.user_id, PeriodType.MONTHLY, date(2026, 1, 1), cat.id, 10000, None, stamp
        )

    renamed = update_category(ctx, conn, cat.id, name="Supermarket", kind=TxnType.EXPENSE)
    assert (renamed.name, renamed.kind) == ("Supermarket", TxnType.EXPENSE)

    with pytest.raises(ConflictError):
        update_category(ctx, conn, cat.id, kind=TxnType.INCOME)
    with pytest.raises(ConflictError):
        delete_category(ctx, conn, cat.id)

    assert get_category(ctx, conn, cat.id).name == "Supermarket"


def test_category_service_delete_unused_succeeds(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Delete an unreferenced category and exclude it from subsequent reads (BR-04)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    cat = create_category(ctx, conn, "Temporary", TxnType.EXPENSE, now=stamp)
    assert cat in list_categories(ctx, conn)

    delete_category(ctx, conn, cat.id)

    with pytest.raises(NotFoundError):
        get_category(ctx, conn, cat.id)
    assert all(item.id != cat.id for item in list_categories(ctx, conn))


def test_category_service_foreign_and_missing_id_identical_not_found(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """User B sees the same NotFoundError for User A's category as for a missing id (BR-06)."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    cat_a = create_category(ctx_a, conn, "Private", TxnType.EXPENSE, now=stamp)
    missing_id = -1

    for action in (
        lambda target: get_category(ctx_b, conn, target),
        lambda target: update_category(ctx_b, conn, target, name="Hacked", kind=TxnType.INCOME),
        lambda target: delete_category(ctx_b, conn, target),
    ):
        with pytest.raises(NotFoundError) as foreign_err:
            action(cat_a.id)
        with pytest.raises(NotFoundError) as missing_err:
            action(missing_id)
        assert str(foreign_err.value) == str(missing_err.value)

    assert get_category(ctx_a, conn, cat_a.id) == cat_a
