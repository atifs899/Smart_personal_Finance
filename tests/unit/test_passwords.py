import pytest

from finance.config import Settings
from finance.errors import ValidationError
from finance.security.passwords import hash_password, verify_password

pytestmark = pytest.mark.unit


def test_password_salts_and_cost_verified(settings: Settings) -> None:
    """Each password hash has a fresh salt and the configured cost (FR-01)."""
    password = "Fictional42"
    hashed = hash_password(password, settings)
    assert hashed != password and hashed.startswith("$2")
    assert int(hashed.split("$")[2]) == settings.bcrypt_rounds
    assert hashed != hash_password(password, settings)
    assert verify_password(password, hashed)
    assert not verify_password("Different42", hashed)
    assert not verify_password("", hashed)
    assert not verify_password(password, "invalid")


@pytest.mark.parametrize("prefix", ["a" * 71, "é" * 35 + "a"])
def test_password_byte_limit_enforced(prefix: str, settings: Settings) -> None:
    """72 UTF-8 bytes work and a longer password cannot match its prefix."""
    password = prefix + "2"
    hashed = hash_password(password, settings)
    assert verify_password(password, hashed)
    with pytest.raises(ValidationError, match="72"):
        hash_password(password + "x", settings)
    assert not verify_password(password + "x", hashed)
