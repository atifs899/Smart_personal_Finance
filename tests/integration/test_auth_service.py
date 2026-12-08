import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

import bcrypt
import pytest

from finance.config import Settings
from finance.db.connection import get_connection
from finance.errors import AppError, AuthenticationError, ConflictError, ValidationError
from finance.models.enums import TxnType
from finance.repositories import category_repo, user_repo
from finance.security.jwt_tokens import verify_token
from finance.services.auth_service import login, register

pytestmark = pytest.mark.integration
PASSWORD = "Fictional42"


def test_register_valid_defaults_and_login_round_trip(
    conn: sqlite3.Connection, settings: Settings, stamp: datetime, caplog: pytest.LogCaptureFixture
) -> None:
    """Verify durable credentials, exact default categories and safe service results."""
    account = register(conn, settings, "Ayesha", "a@example.test", PASSWORD, now=stamp)
    stored = user_repo.get(conn, account.id)
    assert stored and bcrypt.checkpw(PASSWORD.encode(), stored.password_hash.encode())
    assert stored.created_at == stamp
    categories = category_repo.list_for_user(conn, account.id)
    assert len(categories) == 12 and all(c.user_id == account.id for c in categories)
    assert {c.name for c in categories if c.kind == TxnType.INCOME} == {
        "Salary",
        "Freelance",
        "Other Income",
    }
    assert {c.name for c in categories if c.kind == TxnType.EXPENSE} == {
        "Food",
        "Transport",
        "Rent",
        "Utilities",
        "Entertainment",
        "Health",
        "Education",
        "Shopping",
        "Other Expense",
    }
    token, public = login(conn, settings, "AYESHA", PASSWORD, now=stamp)
    assert public == account
    assert set(asdict(public)) == {"id", "username", "email", "role", "created_at"}
    assert verify_token(token, settings, stamp).user_id == account.id
    with pytest.raises(AuthenticationError) as error:
        login(conn, settings, "unknown", PASSWORD)
    for secret in (PASSWORD, stored.password_hash, token):
        assert secret not in caplog.text and secret not in str(error.value)


@pytest.mark.parametrize(
    ("name", "email"), [("AYESHA", "new@example.test"), ("Other", "A@EXAMPLE.TEST")]
)
def test_registration_duplicate_atomic_conflict(
    conn: sqlite3.Connection, settings: Settings, name: str, email: str
) -> None:
    """Case-insensitive duplicates share a message and leave counts unchanged."""
    register(conn, settings, "Ayesha", "a@example.test", PASSWORD)
    with pytest.raises(ConflictError, match=r"^Account details are unavailable\.$"):
        register(conn, settings, name, email, PASSWORD)
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 12


def test_registration_category_failure_rolls_back(
    conn: sqlite3.Connection, settings: Settings, tmp_db_path: Path
) -> None:
    """The second default insert fails after the first succeeded. Neither survives."""
    conn.execute("""CREATE TEMP TRIGGER fail_second BEFORE INSERT ON categories
                    WHEN NEW.name='Freelance' BEGIN SELECT RAISE(ABORT,'test failure'); END""")
    with pytest.raises(AppError, match=r"^Could not complete the database operation\.$"):
        register(conn, settings, "Ayesha", "a@example.test", PASSWORD)
    with closing(get_connection(tmp_db_path)) as other:
        assert other.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        assert other.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0


def test_login_unknown_and_wrong_password_same_failure(
    conn: sqlite3.Connection, settings: Settings
) -> None:
    """Both paths perform one actual bcrypt check with the configured cost (FR-01)."""
    register(conn, settings, "Ayesha", "a@example.test", PASSWORD)
    for name in ("Unknown", "Ayesha"):
        with patch("finance.security.passwords.bcrypt.checkpw", wraps=bcrypt.checkpw) as check:
            with pytest.raises(AuthenticationError, match=r"^Invalid username or password\.$"):
                login(conn, settings, name, "Different42")
            check.assert_called_once()
            candidate, hashed = check.call_args.args
            assert candidate == b"Different42"
            assert int(hashed.split(b"$")[2]) == settings.bcrypt_rounds


def test_registration_invalid_email_precedes_password(
    conn: sqlite3.Connection, settings: Settings
) -> None:
    """Validate identity before hashing or beginning registration."""
    with pytest.raises(ValidationError) as error:
        register(conn, settings, "Ayesha", "", "")
    assert error.value.field == "email"
    assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
