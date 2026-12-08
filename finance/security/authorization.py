"""Identity passed to protected services (FR-02, BR-06)."""

from dataclasses import dataclass
from datetime import datetime

from finance.security.jwt_tokens import VerifiedClaims


@dataclass(frozen=True)
class AuthContext:
    """Authenticated account identity for one protected operation (FR-02)."""

    user_id: int
    issued_at: datetime
    expires_at: datetime


def context_from_verified(claims: VerifiedClaims) -> AuthContext:
    """Build a context from verified claims after the account lookup (BR-16)."""
    return AuthContext(claims.user_id, claims.issued_at, claims.expires_at)
