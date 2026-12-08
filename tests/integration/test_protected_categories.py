import sqlite3
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from finance.config import Settings
from finance.errors import AuthenticationError
from finance.services.auth_service import authenticate, login, register
from finance.services.category_service import list_categories

pytestmark = pytest.mark.integration


def test_protected_categories_two_users_isolated(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Authenticated reads use each verified subject's persisted categories (BR-06)."""
    seen = set()
    for name in ("Ayesha", "Bilal"):
        account = register(conn, settings, name, name + "@example.test", "Fictional42", now=stamp)
        token, _ = login(conn, settings, name, "Fictional42", now=stamp)
        ctx = authenticate(conn, settings, token, now=stamp)
        assert (ctx.user_id, ctx.issued_at, ctx.expires_at) == (
            account.id,
            stamp,
            stamp + timedelta(minutes=settings.jwt_ttl_minutes),
        )
        rows = list_categories(ctx, conn)
        ids = {row.id for row in rows}
        assert len(ids) == 12 and all(row.user_id == account.id for row in rows)
        assert ids.isdisjoint(seen)
        seen.update(ids)


def test_protected_categories_invalid_session_stops_query(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """Reauthenticate for each read and reject an expired or altered token first."""
    register(conn, settings, "Ayesha", "a@example.test", "Fictional42")
    token, _ = login(conn, settings, "Ayesha", "Fictional42", now=stamp)
    header, payload, signature = token.split(".")
    altered = ("B" if signature[0] == "A" else "A") + signature[1:]
    expiry = stamp + timedelta(minutes=settings.jwt_ttl_minutes)
    with patch("finance.repositories.category_repo.list_for_user") as read:
        for candidate, instant, message in [
            (f"{header}.{payload}.{altered}", stamp, "Invalid session."),
            (token, expiry, "Session expired."),
        ]:
            with pytest.raises(AuthenticationError) as error:
                list_categories(authenticate(conn, settings, candidate, now=instant), conn)
            assert str(error.value) == message
        read.assert_not_called()


def test_authenticate_deleted_user_invalid_session(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime
) -> None:
    """A correctly signed session cannot authenticate a removed account (BR-16)."""
    account = register(conn, settings, "Ayesha", "a@example.test", "Fictional42")
    token, _ = login(conn, settings, "Ayesha", "Fictional42", now=stamp)
    conn.execute("DELETE FROM categories WHERE user_id = ?", (account.id,))
    conn.execute("DELETE FROM users WHERE id = ?", (account.id,))
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        authenticate(conn, settings, token, now=stamp)
