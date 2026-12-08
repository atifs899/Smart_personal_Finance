import pytest

from finance.config import Settings
from finance.domain.accounts import validate_identity
from finance.errors import ValidationError
from finance.security.passwords import hash_password

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("name", ["", "ab", "a" * 31, "Bad-name", "Na me", "ábc", "abc\n"])
def test_identity_bad_username_reports_first_field(name: str) -> None:
    """Invalid username takes precedence over invalid email (BR-15)."""
    with pytest.raises(ValidationError) as error:
        validate_identity(name, "")
    assert error.value.field == "username"


@pytest.mark.parametrize("name", ["a_1", "Z" * 30])
def test_identity_username_limits_accepted(name: str) -> None:
    """Accept both username length boundaries and an underscore."""
    validate_identity(name, "fictional@example.test")


@pytest.mark.parametrize(
    "email",
    [
        "",
        "abc",
        "@example.test",
        "a@.test",
        "a@x.",
        "a@x",
        "a@@x.test",
        "a b@x.test",
        "a@b..test",
        "a" * 248 + "@x.test",
    ],
)
def test_identity_invalid_email_reports_field(email: str) -> None:
    """Check invalid forms and 255 characters."""
    with pytest.raises(ValidationError) as error:
        validate_identity("valid_1", email)
    assert error.value.field == "email"


def test_identity_maximum_email_accepted() -> None:
    """254 ASCII characters is the inclusive maximum."""
    validate_identity("valid_1", "a" * 247 + "@x.test")


@pytest.mark.parametrize("password", ["", "abcdef1", "abcdefgh", "12345678", "a" * 72 + "1"])
def test_password_policy_invalid_field(password: str, settings: Settings) -> None:
    """Registration reports the password field on length or composition failures."""
    with pytest.raises(ValidationError) as error:
        hash_password(password, settings)
    assert error.value.field == "password"


def test_password_minimum_accepted(settings: Settings) -> None:
    """Eight UTF-8 bytes with one letter and one digit meet BR-15."""
    assert hash_password("abcdefg1", settings).startswith("$2")
