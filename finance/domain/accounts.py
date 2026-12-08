"""Account identity validation (BR-15)."""

import re

from finance.errors import ValidationError

LOCAL_PART = r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+"
DOMAIN_LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
EMAIL_PATTERN = rf"{LOCAL_PART}(?:\.{LOCAL_PART})*@{DOMAIN_LABEL}(?:\.{DOMAIN_LABEL})+"


def valid_username(username: str) -> bool:
    """Recognize a 3–30 character ASCII login name (BR-15)."""
    return isinstance(username, str) and re.fullmatch(r"[A-Za-z0-9_]{3,30}", username) is not None


def validate_identity(username: str, email: str) -> None:
    """Validate username first, then the simple local@domain.tld address (BR-15)."""
    if not valid_username(username):
        raise ValidationError("Username must be 3–30 letters, digits or underscores.", "username")
    if not isinstance(email, str) or len(email) > 254 or not re.fullmatch(EMAIL_PATTERN, email):
        raise ValidationError("Enter a valid email address of at most 254 characters.", "email")
