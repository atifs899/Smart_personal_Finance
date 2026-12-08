import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from finance.errors import ValidationError
from finance.models.records import User
from finance.repositories import user_repo

pytestmark = pytest.mark.integration


def test_user_lookup_identity_case_insensitive(
    conn: sqlite3.Connection, users: tuple[User, User]
) -> None:
    """Account identities round trip and hashes stay out of repr (FR-01)."""
    first, _ = users
    assert user_repo.get(conn, first.id) == user_repo.get_by_username(conn, "AYESHA") == first
    assert user_repo.get(conn, -1) is None
    assert user_repo.get_by_username(conn, "absent") is None
    assert first.role == "user" and first.password_hash == "fixture"
    assert "fixture" not in repr(first)


@pytest.mark.parametrize(
    ("name", "email"), [("AYESHA", "new@example.test"), ("new", "AYESHA@example.test")]
)
def test_user_duplicate_identity_rejected(
    conn: sqlite3.Connection, users: tuple[User, User], stamp: datetime, name: str, email: str
) -> None:
    """Uniqueness covers username and email irrespective of ASCII case."""
    with pytest.raises(sqlite3.IntegrityError):
        user_repo.create(conn, name, email, "fixture", stamp)


def test_user_timestamp_normalized_to_utc(conn: sqlite3.Connection, stamp: datetime) -> None:
    """Convert an offset timestamp to UTC and reject an unspecified timezone."""
    local = stamp.astimezone(timezone(timedelta(hours=5)))
    user = user_repo.create(conn, "one", "one@example.test", "fixture", local)
    assert user.created_at.isoformat() == stamp.isoformat()
    with pytest.raises(ValidationError):
        user_repo.create(conn, "two", "two@example.test", "fixture", local.replace(tzinfo=None))
