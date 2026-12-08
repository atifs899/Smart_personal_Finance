"""Account creation, sign-in and session authentication (FR-01, FR-02)."""

from datetime import datetime
from sqlite3 import Connection

from finance import clock
from finance.config import Settings
from finance.db.connection import transaction
from finance.db.errors import database_operation
from finance.domain.accounts import valid_username, validate_identity
from finance.errors import AuthenticationError
from finance.models.enums import TxnType
from finance.models.records import PublicUser, User
from finance.repositories import category_repo, user_repo
from finance.security import passwords
from finance.security.authorization import AuthContext, context_from_verified
from finance.security.jwt_tokens import issue_token, verify_token

DEFAULT_CATEGORIES = (
    (TxnType.INCOME, ("Salary", "Freelance", "Other Income")),
    (
        TxnType.EXPENSE,
        (
            "Food",
            "Transport",
            "Rent",
            "Utilities",
            "Entertainment",
            "Health",
            "Education",
            "Shopping",
            "Other Expense",
        ),
    ),
)


def _public_user(user: User) -> PublicUser:
    return PublicUser(user.id, user.username, user.email, user.role, user.created_at)


def register(
    conn: Connection,
    settings: Settings,
    username: str,
    email: str,
    password: str,
    *,
    now: datetime | None = None,
) -> PublicUser:
    """Create an account and all twelve default categories atomically (BR-05, BR-15)."""
    validate_identity(username, email)
    hashed = passwords.hash_password(password, settings)
    instant = clock.now_utc() if now is None else now
    with database_operation(), transaction(conn):
        with database_operation(unique_conflict="Account details are unavailable."):
            user = user_repo.create(conn, username, email, hashed, instant)
        for kind, names in DEFAULT_CATEGORIES:
            for name in names:
                category_repo.create(conn, user.id, name, kind, instant)
    return _public_user(user)


def login(
    conn: Connection,
    settings: Settings,
    username: str,
    password: str,
    *,
    now: datetime | None = None,
) -> tuple[str, PublicUser]:
    """Check credentials and issue a session with a hash-free public account (FR-01)."""
    with database_operation():
        user = user_repo.get_by_username(conn, username) if valid_username(username) else None
    if user is None:
        passwords.dummy_check(password, settings)
    elif passwords.verify_password(password, user.password_hash):
        return issue_token(user.id, settings, now), _public_user(user)
    raise AuthenticationError("Invalid username or password.")


def authenticate(
    conn: Connection, settings: Settings, token: str | None, *, now: datetime | None = None
) -> AuthContext:
    """Validate this operation's session and confirm its account still exists (BR-16)."""
    claims = verify_token(token, settings, now)
    with database_operation():
        user = user_repo.get(conn, claims.user_id)
    if user is None:
        raise AuthenticationError("Invalid session.")
    return context_from_verified(claims)
