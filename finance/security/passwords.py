"""Password policy and bcrypt operations (BR-15, FR-01)."""

import bcrypt

from finance.config import Settings
from finance.errors import ValidationError


def _password_bytes(password: str) -> bytes:
    if not isinstance(password, str):
        raise ValidationError("Enter a password.", "password")
    try:
        encoded = password.encode("utf-8")
    except UnicodeEncodeError:
        raise ValidationError("Enter a valid UTF-8 password.", "password") from None
    if not 8 <= len(encoded) <= 72:
        raise ValidationError("Password must be 8 to 72 UTF-8 bytes.", "password")
    return encoded


def hash_password(password: str, settings: Settings) -> str:
    """Validate a new password and generate a fresh salted bcrypt hash (BR-15)."""
    encoded = _password_bytes(password)
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ValidationError("Password must contain a letter and a digit.", "password")
    return bcrypt.hashpw(encoded, bcrypt.gensalt(settings.bcrypt_rounds)).decode("ascii")


def verify_password(password: str, stored_hash: str) -> bool:
    """Check a password without exposing it or bcrypt errors (FR-01)."""
    try:
        return bcrypt.checkpw(_password_bytes(password), stored_hash.encode("ascii"))
    except (ValidationError, ValueError):
        return False


def dummy_check(password: str, settings: Settings) -> None:
    """Perform one bcrypt verification at the configured cost for a missing account."""
    # A bcrypt record consists of a salt prefix and a 31-character checksum.
    # The dummy checksum is public filler. Its verification result is discarded.
    dummy_hash = bcrypt.gensalt(settings.bcrypt_rounds) + b"." * 31
    verify_password(password, dummy_hash.decode("ascii"))
