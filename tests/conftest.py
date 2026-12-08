"""Provide a fresh test environment and database path for each test (T2)."""

import secrets
from pathlib import Path

import pytest

from finance.config import Settings, load_settings


@pytest.fixture
def tmp_db_path(tmp_path: Path) -> Path:
    """Return a database path private to the current test."""
    return tmp_path / "test.db"


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_db_path: Path) -> None:
    """Override local settings and keep relative fallback paths inside tmp_path."""
    monkeypatch.chdir(tmp_db_path.parent)
    monkeypatch.setenv("FINANCE_DB_PATH", str(tmp_db_path))
    monkeypatch.setenv("JWT_SECRET", secrets.token_urlsafe(32))
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")
    monkeypatch.delenv("JWT_TTL_MINUTES", raising=False)
    monkeypatch.delenv("CURRENCY", raising=False)


@pytest.fixture
def settings(isolated_environment: None) -> Settings:
    """Load settings from the isolated test environment."""
    return load_settings()
