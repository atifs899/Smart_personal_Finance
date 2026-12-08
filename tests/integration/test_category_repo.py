import sqlite3
from datetime import datetime

import pytest

from finance.models.enums import TxnType
from finance.models.records import User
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
