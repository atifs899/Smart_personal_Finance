import sqlite3
from datetime import date, datetime, timedelta

import pytest

from finance.domain.periods import Period
from finance.models.enums import TxnType
from finance.models.records import User
from finance.repositories import category_repo
from finance.repositories import transaction_repo as repo

pytestmark = pytest.mark.integration


def test_transaction_crud_scoped_to_owner(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime
) -> None:
    """Protect all transaction operations and preserve creation time on update (FR-03)."""
    a, b = users
    kind = TxnType.EXPENSE
    food = category_repo.create(conn, a.id, "Food", kind, stamp)
    other = category_repo.create(conn, b.id, "Food", kind, stamp)
    day = stamp.date()
    row = repo.create(conn, a.id, food.id, kind, 100, day, None, stamp)
    for target in (row.id, -1):
        assert repo.get(conn, b.id, target) is None
        assert repo.update(conn, b.id, target, other.id, kind, 999, day, "wrong", stamp) == 0
        assert repo.delete(conn, b.id, target) == 0
    assert repo.list_for_user(conn, b.id) == []
    with pytest.raises(sqlite3.IntegrityError):
        repo.update(conn, a.id, row.id, other.id, kind, 999, day, "wrong", stamp)
    assert repo.get(conn, a.id, row.id) == row
    later = stamp + timedelta(days=1)
    assert repo.update(conn, a.id, row.id, food.id, kind, 202, later.date(), "new", later) == 1
    changed = repo.get(conn, a.id, row.id)
    assert (
        changed.amount_minor,
        changed.description,
        changed.txn_date,
        changed.created_at,
        changed.updated_at,
    ) == (202, "new", later.date(), stamp, later)
    assert repo.delete(conn, a.id, row.id) == 1
    assert repo.get(conn, a.id, row.id) is None


def test_transaction_filters_and_aggregates_owner_scoped(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime
) -> None:
    """Verify endpoint inclusion, tie ordering and independent integer totals (BR-06)."""
    a, b = users
    income, expense = TxnType.INCOME, TxnType.EXPENSE
    food = category_repo.create(conn, a.id, "Food", expense, stamp)
    rent = category_repo.create(conn, a.id, "Rent", expense, stamp)
    salary = category_repo.create(conn, a.id, "Salary", income, stamp)
    foreign = category_repo.create(conn, b.id, "Rent", expense, stamp)
    period = Period(date(2025, 12, 31), date(2026, 1, 1))
    early = repo.create(conn, a.id, food.id, expense, 25, period.start, None, stamp)
    late = repo.create(conn, a.id, food.id, expense, 75, period.end, None, stamp)
    paid = repo.create(conn, a.id, salary.id, income, 500, period.end, None, stamp)
    housing = repo.create(conn, a.id, rent.id, expense, 121, period.end, None, stamp)
    repo.create(conn, b.id, foreign.id, expense, 999, period.end, None, stamp)
    repo.create(conn, a.id, food.id, expense, 999, date(2025, 12, 30), None, stamp)
    repo.create(conn, a.id, food.id, expense, 999, date(2026, 1, 2), None, stamp)
    assert repo.list_for_user(conn, a.id, period=period) == [housing, paid, late, early]
    assert repo.list_for_user(conn, a.id, period=period, txn_type=expense, category_id=food.id) == [
        late,
        early,
    ]
    assert repo.list_for_user(conn, a.id, txn_type=income) == [paid]
    assert repo.list_for_user(conn, a.id, category_id=foreign.id) == []
    assert repo.sum_by_type(conn, a.id, period) == {expense: 221, income: 500}
    assert repo.expense_by_category(conn, a.id, period) == {food.id: 100, rent.id: 121}
    assert repo.sums_by_month(conn, a.id, period) == {
        ("2025-12", expense): 25,
        ("2026-01", expense): 196,
        ("2026-01", income): 500,
    }
    empty = Period(date(2026, 2, 1), date(2026, 2, 28))
    for aggregate in (repo.sum_by_type, repo.expense_by_category, repo.sums_by_month):
        assert aggregate(conn, a.id, empty) == {}
