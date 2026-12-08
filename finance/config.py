"""Environment settings from PRD section 3."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from finance.errors import ConfigError


@dataclass(frozen=True)
class Settings:
    """Validated application settings. Keep the signing secret out of repr (R1)."""

    jwt_secret: str = field(repr=False)
    jwt_ttl_minutes: int
    db_path: Path
    bcrypt_rounds: int
    currency: str


def _integer(env: Mapping[str, str], name: str, default: int, low: int, high: int) -> int:
    message = f"{name} must be an integer from {low} to {high}."
    try:
        value = int(env.get(name, str(default)))
    except ValueError:
        raise ConfigError(message) from None
    if not low <= value <= high:
        raise ConfigError(message)
    return value


def load_settings(env: Mapping[str, str] = os.environ) -> Settings:
    """Read and validate settings before startup (PRD §3, R1)."""
    secret = env.get("JWT_SECRET", "")
    if len(secret) < 32:
        raise ConfigError("JWT_SECRET must contain at least 32 characters.")
    db_path = env.get("FINANCE_DB_PATH", "data/finance.db")
    if not db_path.strip():
        raise ConfigError("FINANCE_DB_PATH must contain a file path.")
    return Settings(
        jwt_secret=secret,
        jwt_ttl_minutes=_integer(env, "JWT_TTL_MINUTES", 60, 1, 1440),
        db_path=Path(db_path),
        bcrypt_rounds=_integer(env, "BCRYPT_ROUNDS", 12, 4, 15),
        currency=env.get("CURRENCY", "PKR"),
    )
