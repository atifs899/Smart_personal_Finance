import sqlite3
from datetime import date, datetime

import pytest

from finance.models.enums import PeriodType, TxnType
from finance.models.records import User
from finance.repositories import budget_repo, transaction_repo
from finance.repositories import category_repo as repo

pytestmark = pytest.mark.integration


def test_category_crud_scoped_to_owner(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime
) -> None:
    """Foreign and missing IDs behave identically throughout category CRUD (BR-06)."""
    a, b = users
    item = repo.create(conn, a.id, "Food", TxnType.EXPENSE, stamp)
    assert repo.list_for_user(conn, b.id) == []
    other = repo.create(conn, b.id, "Food", TxnType.EXPENSE, stamp)
    with pytest.raises(sqlite3.IntegrityError):
        repo.create(conn, a.id, "FOOD", TxnType.INCOME, stamp)
    for target in (item.id, -1):
        assert repo.get(conn, b.id, target) is None
        assert repo.update(conn, b.id, target, "wrong", TxnType.INCOME) == 0
        assert repo.delete(conn, b.id, target) == 0
    assert repo.list_for_user(conn, a.id) == [item]
    assert repo.update(conn, a.id, item.id, "Salary", TxnType.INCOME) == 1
    changed = repo.get(conn, a.id, item.id)
    assert (changed.name, changed.kind) == ("Salary", TxnType.INCOME)
    assert repo.delete(conn, a.id, item.id) == 1
    assert repo.get(conn, a.id, item.id) is None
    assert repo.list_for_user(conn, b.id) == [other]


def test_category_is_used_scoped_to_owner(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime
) -> None:
    """is_used detects transactions and category budgets only for the owning user."""
    a, b = users
    txn_cat = repo.create(conn, a.id, "Food", TxnType.EXPENSE, stamp)
    budget_cat = repo.create(conn, a.id, "Rent", TxnType.EXPENSE, stamp)
    budget_repo.create(conn, a.id, PeriodType.MONTHLY, date(2026, 1, 1), None, 5000, 1000, stamp)

    assert not repo.is_used(conn, a.id, txn_cat.id)
    assert not repo.is_used(conn, a.id, budget_cat.id)

    transaction_repo.create(
        conn, a.id, txn_cat.id, TxnType.EXPENSE, 500, date(2026, 1, 2), None, stamp
    )
    budget_repo.create(
        conn, a.id, PeriodType.MONTHLY, date(2026, 1, 1), budget_cat.id, 3000, None, stamp
    )

    assert repo.is_used(conn, a.id, txn_cat.id)
    assert repo.is_used(conn, a.id, budget_cat.id)
    assert not repo.is_used(conn, b.id, txn_cat.id)
    assert not repo.is_used(conn, b.id, budget_cat.id)
