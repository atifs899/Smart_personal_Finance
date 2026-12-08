import sqlite3
from datetime import date, datetime, timedelta

import pytest

from finance.models.enums import PeriodType, TxnType
from finance.models.records import User
from finance.repositories import budget_repo as repo
from finance.repositories import category_repo

pytestmark = pytest.mark.integration


def test_budget_crud_scoped_to_owner(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime
) -> None:
    """Budget reads, edits and deletes respect the owner and preserve creation time."""
    a, b = users
    start = date(2026, 1, 1)
    monthly = PeriodType.MONTHLY
    overall = repo.create(conn, a.id, monthly, start, None, 1200, 0, stamp)
    assert repo.list_for_user(conn, b.id) == []
    other = repo.create(conn, b.id, monthly, start, None, 750, None, stamp)
    food = category_repo.create(conn, a.id, "Food", TxnType.EXPENSE, stamp)
    weekly = repo.create(conn, a.id, PeriodType.WEEKLY, date(2026, 1, 5), food.id, 500, None, stamp)
    for target in (overall.id, -1):
        assert repo.get(conn, b.id, target) is None
        assert repo.update(conn, b.id, target, monthly, start, None, 1, None, stamp) == 0
        assert repo.delete(conn, b.id, target) == 0
    assert repo.list_for_user(conn, a.id, period_type=monthly, period_start=start) == [overall]
    assert repo.list_for_user(conn, a.id, period_type=PeriodType.WEEKLY) == [weekly]
    assert repo.list_for_user(conn, a.id, period_start=start) == [overall]
    later = stamp + timedelta(hours=2)
    assert repo.update(conn, a.id, overall.id, monthly, start, None, 2400, 300, later) == 1
    changed = repo.get(conn, a.id, overall.id)
    assert (
        changed.allocated_minor,
        changed.savings_target_minor,
        changed.created_at,
        changed.updated_at,
    ) == (2400, 300, stamp, later)
    assert repo.delete(conn, a.id, overall.id) == 1
    assert repo.get(conn, a.id, overall.id) is None
    assert repo.list_for_user(conn, b.id) == [other]
