"""Errors that callers can handle at the application boundary (R8)."""


class AppError(Exception):
    """Base exception for expected application failures."""


class ValidationError(AppError):
    """Describe an invalid input and optionally identify its field (FR-01)."""

    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class AuthenticationError(AppError):
    """Indicate that credentials or a session could not be validated (FR-02)."""


class NotFoundError(AppError):
    """Indicate that a record is unavailable to this user (BR-06)."""


class ConflictError(AppError):
    """Indicate that a change conflicts with existing data (BR-04)."""


class ConfigError(AppError):
    """Indicate that startup settings are invalid (PRD §3)."""
