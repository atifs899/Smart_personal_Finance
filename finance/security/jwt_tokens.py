"""Signed local sessions with an injectable UTC clock (BR-16)."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from finance import clock
from finance.config import Settings
from finance.errors import AuthenticationError, ValidationError

ISSUER = "smart-finance-local"
MAX_USER_ID = 2**63 - 1
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class VerifiedClaims:
    """Typed fields extracted after successful signature and claim checks (BR-16)."""

    user_id: int
    issued_at: datetime
    expires_at: datetime


def _now(now: datetime | None) -> datetime:
    instant = clock.now_utc() if now is None else now
    if instant.utcoffset() is None:
        raise ValidationError("Session clock requires a timezone.")
    return instant.astimezone(UTC)


def issue_token(user_id: int, settings: Settings, now: datetime | None = None) -> str:
    """Issue a signed token using the configured lifetime (BR-16)."""
    if type(user_id) is not int or not 1 <= user_id <= MAX_USER_ID:
        raise ValidationError("Invalid account id.")
    issued = int(_now(now).timestamp())
    claims = {
        "sub": str(user_id),
        "iat": issued,
        "exp": issued + settings.jwt_ttl_minutes * 60,
        "iss": ISSUER,
        "jti": uuid4().hex,
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")


def _claims(payload: dict) -> VerifiedClaims:
    subject = payload["sub"]
    if not isinstance(subject, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", subject):
        raise ValueError
    if int(subject) > MAX_USER_ID or not re.fullmatch(r"[0-9a-f]{32}", payload["jti"]):
        raise ValueError
    issued, expires = payload["iat"], payload["exp"]
    if type(issued) is not int or type(expires) is not int or issued >= expires:
        raise ValueError
    return VerifiedClaims(
        int(subject), EPOCH + timedelta(seconds=issued), EPOCH + timedelta(seconds=expires)
    )


def verify_token(
    token: str | None, settings: Settings, now: datetime | None = None
) -> VerifiedClaims:
    """Verify signature, issuer, required claims and exact clock boundaries (BR-16)."""
    instant = _now(now)
    if not isinstance(token, str) or not token:
        raise AuthenticationError("Invalid session.")
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=["HS256"],
            issuer=ISSUER,
            options={
                "require": ["exp", "iat", "sub", "iss", "jti"],
                "verify_signature": True,
                "verify_iss": True,
                "verify_iat": False,
                "verify_exp": False,
            },
            leeway=0,
        )
        claims = _claims(payload)
    except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError, RecursionError):
        raise AuthenticationError("Invalid session.") from None
    if instant < claims.issued_at:
        raise AuthenticationError("Invalid session.")
    if instant >= claims.expires_at:
        raise AuthenticationError("Session expired.")
    return claims
