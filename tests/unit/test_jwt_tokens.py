import base64
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
import pytest

from finance.config import Settings
from finance.errors import AuthenticationError
from finance.security.jwt_tokens import issue_token, verify_token

pytestmark = pytest.mark.unit
NOW = datetime(2032, 1, 1, tzinfo=UTC)


@pytest.fixture
def payload(settings: Settings) -> dict:
    """Decode a locally issued test token for independently checking its claims."""
    token = issue_token(42, settings, NOW)
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=["HS256"],
        options={"verify_iat": False, "verify_exp": False},
    )


def test_jwt_issued_claims_match_contract(settings: Settings, payload: dict) -> None:
    """Check all five claims, unique UUIDs, configured TTL and pinned algorithm."""
    token = issue_token(42, settings, NOW)
    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    assert set(payload) == {"sub", "iss", "exp", "iat", "jti"}
    assert payload["sub"] == "42" and payload["iss"] == "smart-finance-local"
    assert payload["iat"] == int(NOW.timestamp())
    assert payload["exp"] == payload["iat"] + settings.jwt_ttl_minutes * 60
    assert UUID(hex=payload["jti"]).hex == payload["jti"]
    assert jwt.decode(token, options={"verify_signature": False})["jti"] != payload["jti"]
    short = replace(settings, jwt_ttl_minutes=1)
    assert verify_token(issue_token(42, short, NOW), short, NOW).expires_at == NOW + timedelta(
        minutes=1
    )


def test_jwt_clock_boundaries_enforced(settings: Settings) -> None:
    """Use injected instants immediately before, at and after both boundaries."""
    expiry = NOW + timedelta(minutes=settings.jwt_ttl_minutes)
    tick = timedelta(microseconds=1)
    token = issue_token(1, settings, NOW)
    for instant in (NOW, expiry - tick):
        claims = verify_token(token, settings, instant)
        assert (claims.user_id, claims.issued_at, claims.expires_at) == (1, NOW, expiry)
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        verify_token(token, settings, NOW - tick)
    for instant in (expiry, expiry + tick):
        with pytest.raises(AuthenticationError, match=r"^Session expired\.$"):
            verify_token(token, settings, instant)


@pytest.mark.parametrize("token", [None, "", "abc", "a.b.c"])
def test_jwt_malformed_invalid_session(token: str | None, settings: Settings) -> None:
    """Missing and malformed sessions get the generic message."""
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        verify_token(token, settings, NOW)


@pytest.mark.parametrize("claim", ["iat", "exp", "iss", "jti", "sub"])
def test_jwt_required_claim_missing_rejected(claim: str, settings: Settings, payload: dict) -> None:
    """Each individual required claim is enforced."""
    del payload[claim]
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        verify_token(token, settings, NOW)


@pytest.mark.parametrize(
    ("claim", "value"),
    [
        ("iss", "other"),
        ("sub", 1),
        ("sub", "x"),
        ("sub", "0"),
        ("sub", "-1"),
        ("sub", str(2**63)),
        ("iat", True),
        ("exp", "123"),
        ("iat", 1.5),
        ("exp", 10**50),
        ("exp", 0),
        ("jti", 1),
        ("jti", ""),
        ("jti", "z" * 32),
    ],
)
def test_jwt_invalid_claim_rejected(
    claim: str, value: object, settings: Settings, payload: dict
) -> None:
    """Reject improperly typed fields, unrepresentable timestamps and invalid identities."""
    payload[claim] = value
    token = jwt.encode(payload, settings.jwt_secret, algorithm="HS256")
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        verify_token(token, settings, NOW)


@pytest.mark.parametrize("algorithm", ["none", "HS384"])
def test_jwt_wrong_algorithm_rejected(algorithm: str, settings: Settings, payload: dict) -> None:
    """Only a valid HS256 signature is accepted."""
    token = jwt.encode(
        payload, None if algorithm == "none" else settings.jwt_secret * 2, algorithm=algorithm
    )
    with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
        verify_token(token, settings, NOW)


def test_jwt_modified_payload_and_wrong_key_rejected(settings: Settings, payload: dict) -> None:
    """Changing either the signing key or signed payload invalidates the session."""
    token = issue_token(42, settings, NOW)
    header, _, signature = token.split(".")
    payload["sub"] = "43"
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
    for invalid in (
        f"{header}.{encoded}.{signature}",
        jwt.encode(payload, settings.jwt_secret + "x", algorithm="HS256"),
    ):
        with pytest.raises(AuthenticationError, match=r"^Invalid session\.$"):
            verify_token(invalid, settings, NOW)
