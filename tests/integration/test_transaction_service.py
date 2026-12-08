import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from finance.config import Settings
from finance.errors import NotFoundError, ValidationError
from finance.models.enums import TxnType
from finance.security.authorization import AuthContext
from finance.services.auth_service import authenticate, login, register
from finance.services.category_service import list_categories
from finance.services.transaction_service import (
    create_transaction,
    delete_transaction,
    get_transaction,
    list_transactions,
    update_transaction,
)

pytestmark = pytest.mark.integration
PASSWORD = "Fictional42"


def _auth_context(
    conn: sqlite3.Connection, settings: Settings, username: str, stamp: datetime
) -> AuthContext:
    register(conn, settings, username, f"{username.lower()}@example.test", PASSWORD, now=stamp)
    token, _ = login(conn, settings, username, PASSWORD, now=stamp)
    return authenticate(conn, settings, token, now=stamp)


def _category_id(ctx: AuthContext, conn: sqlite3.Connection, name: str) -> int:
    for item in list_categories(ctx, conn):
        if item.name == name:
            return item.id
    raise AssertionError(f"Missing default category {name!r}")


@pytest.mark.parametrize("bad_amount", [0, -1, 0.001, "0.001", "1000000000.00", Decimal("0")])
def test_transaction_service_invalid_amount_rejected(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, bad_amount: object
) -> None:
    """Reject non-positive, >2dp and over-max amounts on create and update (BR-01)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    today = stamp.date()

    with pytest.raises(ValidationError) as create_err:
        create_transaction(
            ctx, conn, food_id, TxnType.EXPENSE, bad_amount, today, today=today, now=stamp
        )
    assert create_err.value.field == "amount"

    created = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "12.50", today, today=today, now=stamp
    )
    with pytest.raises(ValidationError) as update_err:
        update_transaction(
            ctx,
            conn,
            created.id,
            food_id,
            TxnType.EXPENSE,
            bad_amount,
            today,
            today=today,
            now=stamp,
        )
    assert update_err.value.field == "amount"
    assert get_transaction(ctx, conn, created.id) == created


@pytest.mark.parametrize(
    ("raw_amount", "expected_minor"),
    [(0.01, 1), ("0.01", 1), ("999999999.99", 99999999999), (Decimal("999999999.99"), 99999999999)],
)
def test_transaction_service_amount_boundaries_accepted(
    conn: sqlite3.Connection,
    settings: Settings,
    stamp: datetime,
    raw_amount: object,
    expected_minor: int,
) -> None:
    """Accept minimum 0.01 and maximum 999,999,999.99 amounts in minor units (BR-01)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    today = stamp.date()

    created = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, raw_amount, today, today=today, now=stamp
    )
    assert created.amount_minor == expected_minor


def test_transaction_service_date_boundaries_and_format(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Accept 2000-01-01 through today and reject tomorrow, 1999-12-31, or bad format (BR-02)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    today = date(2026, 3, 15)

    on_today = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "10.00", today, today=today, now=stamp
    )
    on_min = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "10.00", date(2000, 1, 1), today=today, now=stamp
    )
    assert (on_today.txn_date, on_min.txn_date) == (today, date(2000, 1, 1))

    for bad_date in (today + timedelta(days=1), date(1999, 12, 31), "2026/03/15", "not-a-date"):
        with pytest.raises(ValidationError) as err:
            create_transaction(
                ctx, conn, food_id, TxnType.EXPENSE, "10.00", bad_date, today=today, now=stamp
            )
        assert err.value.field == "date"


def test_transaction_service_type_category_kind_mismatch_rejected(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Reject transactions whose type differs from the category's kind (BR-03)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    salary_id = _category_id(ctx, conn, "Salary")
    today = stamp.date()

    with pytest.raises(ValidationError) as create_err:
        create_transaction(
            ctx, conn, food_id, TxnType.INCOME, "25.00", today, today=today, now=stamp
        )
    assert create_err.value.field == "type"

    created = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "25.00", today, today=today, now=stamp
    )
    with pytest.raises(ValidationError) as update_err:
        update_transaction(
            ctx,
            conn,
            created.id,
            salary_id,
            TxnType.EXPENSE,
            "25.00",
            today,
            today=today,
            now=stamp,
        )
    assert update_err.value.field == "type"
    assert get_transaction(ctx, conn, created.id) == created


def test_transaction_service_description_length_boundaries(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Allow descriptions up to 200 chars and reject 201 chars (FR-03)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    today = stamp.date()
    max_desc = "a" * 200

    created = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "5.00", today, max_desc, today=today, now=stamp
    )
    assert created.description == max_desc

    with pytest.raises(ValidationError) as err:
        create_transaction(
            ctx, conn, food_id, TxnType.EXPENSE, "5.00", today, "a" * 201, today=today, now=stamp
        )
    assert err.value.field == "description"


def test_transaction_service_crud_round_trip_and_timestamps(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Create, get, update (advancing updated_at only) and delete an owned transaction (FR-03)."""
    ctx = _auth_context(conn, settings, "Ayesha", stamp)
    food_id = _category_id(ctx, conn, "Food")
    salary_id = _category_id(ctx, conn, "Salary")
    day = stamp.date()

    created = create_transaction(
        ctx, conn, food_id, TxnType.EXPENSE, "42.50", day, "Lunch", today=day, now=stamp
    )
    assert get_transaction(ctx, conn, created.id) == created
    assert (
        created.user_id,
        created.category_id,
        created.type,
        created.amount_minor,
        created.txn_date,
        created.description,
        created.created_at,
        created.updated_at,
    ) == (ctx.user_id, food_id, TxnType.EXPENSE, 4250, day, "Lunch", stamp, stamp)

    later = stamp + timedelta(hours=3)
    new_day = day - timedelta(days=1)
    updated = update_transaction(
        ctx,
        conn,
        created.id,
        salary_id,
        TxnType.INCOME,
        "1000.00",
        new_day,
        "Paycheck",
        today=day,
        now=later,
    )
    assert get_transaction(ctx, conn, created.id) == updated
    assert (
        updated.category_id,
        updated.type,
        updated.amount_minor,
        updated.txn_date,
        updated.description,
        updated.created_at,
        updated.updated_at,
    ) == (salary_id, TxnType.INCOME, 100000, new_day, "Paycheck", stamp, later)

    delete_transaction(ctx, conn, created.id)
    with pytest.raises(NotFoundError):
        get_transaction(ctx, conn, created.id)


def test_transaction_service_cross_user_isolation_and_unchanged_row(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """User B gets identical NotFoundError for A's IDs and rejected updates leave A unchanged."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    food_a = _category_id(ctx_a, conn, "Food")
    food_b = _category_id(ctx_b, conn, "Food")
    day = stamp.date()
    txn_a = create_transaction(
        ctx_a, conn, food_a, TxnType.EXPENSE, "19.99", day, "Original", today=day, now=stamp
    )
    missing_id = -1

    for action in (
        lambda target: get_transaction(ctx_b, conn, target),
        lambda target: update_transaction(
            ctx_b,
            conn,
            target,
            food_b,
            TxnType.EXPENSE,
            "99.99",
            day,
            "Tampered",
            today=day,
            now=stamp + timedelta(days=1),
        ),
        lambda target: delete_transaction(ctx_b, conn, target),
    ):
        with pytest.raises(NotFoundError) as foreign_err:
            action(txn_a.id)
        with pytest.raises(NotFoundError) as missing_err:
            action(missing_id)
        assert str(foreign_err.value) == str(missing_err.value)

    for ctx_caller, foreign_cat in ((ctx_b, food_a), (ctx_a, food_b)):
        with pytest.raises(NotFoundError) as foreign_cat_err:
            create_transaction(
                ctx_caller, conn, foreign_cat, TxnType.EXPENSE, "10.00", day, today=day, now=stamp
            )
        with pytest.raises(NotFoundError) as missing_cat_err:
            create_transaction(
                ctx_caller, conn, missing_id, TxnType.EXPENSE, "10.00", day, today=day, now=stamp
            )
        assert str(foreign_cat_err.value) == str(missing_cat_err.value)

    with pytest.raises(NotFoundError) as cross_update_err:
        update_transaction(
            ctx_a,
            conn,
            txn_a.id,
            food_b,
            TxnType.EXPENSE,
            "88.88",
            day,
            "Cross",
            today=day,
            now=stamp + timedelta(days=1),
        )
    with pytest.raises(NotFoundError) as missing_update_cat_err:
        update_transaction(
            ctx_a,
            conn,
            txn_a.id,
            missing_id,
            TxnType.EXPENSE,
            "88.88",
            day,
            "Cross",
            today=day,
            now=stamp + timedelta(days=1),
        )
    assert str(cross_update_err.value) == str(missing_update_cat_err.value)
    assert get_transaction(ctx_a, conn, txn_a.id) == txn_a


def test_transaction_service_list_filters_ordering_and_isolation(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Filter independently/combined with inclusive dates, desc ordering, and owner isolation."""
    ctx_a = _auth_context(conn, settings, "Ayesha", stamp)
    ctx_b = _auth_context(conn, settings, "Bilal", stamp)
    food_a = _category_id(ctx_a, conn, "Food")
    rent_a = _category_id(ctx_a, conn, "Rent")
    salary_a = _category_id(ctx_a, conn, "Salary")
    food_b = _category_id(ctx_b, conn, "Food")
    today = date(2026, 1, 20)

    assert list_transactions(ctx_a, conn) == []

    t1 = create_transaction(
        ctx_a, conn, food_a, TxnType.EXPENSE, "10.00", date(2026, 1, 5), today=today, now=stamp
    )
    t2 = create_transaction(
        ctx_a, conn, food_a, TxnType.EXPENSE, "20.00", date(2026, 1, 10), today=today, now=stamp
    )
    t3 = create_transaction(
        ctx_a, conn, rent_a, TxnType.EXPENSE, "30.00", date(2026, 1, 10), today=today, now=stamp
    )
    t4 = create_transaction(
        ctx_a, conn, salary_a, TxnType.INCOME, "100.00", date(2026, 1, 15), today=today, now=stamp
    )
    create_transaction(
        ctx_b, conn, food_b, TxnType.EXPENSE, "99.00", date(2026, 1, 10), today=today, now=stamp
    )

    # Default list: User B excluded, sorted by date desc then id desc on equal dates.
    assert list_transactions(ctx_a, conn) == [t4, t3, t2, t1]

    # Individual filters and inclusive start/end bounds.
    assert list_transactions(ctx_a, conn, start=date(2026, 1, 10)) == [t4, t3, t2]
    assert list_transactions(ctx_a, conn, end=date(2026, 1, 10)) == [t3, t2, t1]
    assert list_transactions(ctx_a, conn, start=date(2026, 1, 10), end=date(2026, 1, 10)) == [
        t3,
        t2,
    ]
    assert list_transactions(ctx_a, conn, type=TxnType.INCOME) == [t4]
    assert list_transactions(ctx_a, conn, category_id=food_a) == [t2, t1]

    # Combined filters and empty results.
    assert list_transactions(
        ctx_a,
        conn,
        start=date(2026, 1, 6),
        end=date(2026, 1, 15),
        type=TxnType.EXPENSE,
        category_id=food_a,
    ) == [t2]
    assert list_transactions(ctx_a, conn, start=date(2026, 2, 1)) == []
    assert list_transactions(ctx_a, conn, category_id=food_b) == []
    with pytest.raises(ValidationError):
        list_transactions(ctx_a, conn, start=date(2026, 1, 15), end=date(2026, 1, 10))
