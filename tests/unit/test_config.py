from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from finance.config import Settings, load_settings
from finance.errors import ConfigError

pytestmark = pytest.mark.unit


def test_settings_defaults_match_prd(settings: Settings) -> None:
    """An explicit environment can exercise defaults without opening a database."""
    defaults = load_settings({"JWT_SECRET": settings.jwt_secret})
    assert defaults.jwt_ttl_minutes == 60
    assert defaults.bcrypt_rounds == 12
    assert defaults.currency == "PKR"
    assert defaults.db_path == Path("data/finance.db")


@pytest.mark.parametrize("length", [None, 0, 31, 32, 33])
def test_settings_secret_length_enforced(length: int | None, settings: Settings) -> None:
    """Check the required secret and its exact lower bound."""
    env = {} if length is None else {"JWT_SECRET": settings.jwt_secret[:length]}
    if length is None or length < 32:
        with pytest.raises(ConfigError, match="JWT_SECRET") as error:
            load_settings(env)
        if length:
            assert env["JWT_SECRET"] not in str(error.value)
    else:
        assert load_settings(env).jwt_secret == env["JWT_SECRET"]


@pytest.mark.parametrize(
    ("name", "field", "low", "high"),
    [("JWT_TTL_MINUTES", "jwt_ttl_minutes", 1, 1440), ("BCRYPT_ROUNDS", "bcrypt_rounds", 4, 15)],
)
def test_settings_integer_bounds_enforced(
    name: str, field: str, low: int, high: int, settings: Settings
) -> None:
    """Check each inclusive bound, adjacent values and invalid integer inputs."""
    env = {"JWT_SECRET": settings.jwt_secret}
    for value in (low, low + 1, high - 1, high):
        assert getattr(load_settings({**env, name: str(value)}), field) == value
    for invalid in ("", "invalid", "1.5", "-1", "0", str(low - 1), str(high + 1)):
        with pytest.raises(ConfigError, match=name):
            load_settings({**env, name: invalid})


def test_settings_blank_path_rejected(settings: Settings) -> None:
    """An empty path cannot name the configured database file."""
    with pytest.raises(ConfigError, match="FINANCE_DB_PATH"):
        load_settings({"JWT_SECRET": settings.jwt_secret, "FINANCE_DB_PATH": " "})


def test_settings_environment_overrides_used(
    settings: Settings, tmp_db_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Read from the process environment with isolated database and currency overrides."""
    monkeypatch.setenv("CURRENCY", "USD")
    assert load_settings().currency == "USD"
    assert settings.bcrypt_rounds == 4
    assert settings.db_path == tmp_db_path
    assert Path.cwd() == tmp_db_path.parent


def test_settings_frozen_and_secret_hidden(settings: Settings) -> None:
    """Protect loaded settings from reassignment and accidental secret display."""
    assert settings.jwt_secret not in repr(settings)
    with pytest.raises(FrozenInstanceError):
        settings.currency = "EUR"
