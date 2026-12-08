import pytest

from finance.errors import (
    AppError,
    AuthenticationError,
    ConfigError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "error_type", [ValidationError, AuthenticationError, NotFoundError, ConflictError, ConfigError]
)
def test_errors_domain_failure_caught_by_base(error_type: type[AppError]) -> None:
    """A single application boundary can catch each expected error (R8)."""
    with pytest.raises(AppError, match="example"):
        raise error_type("example")


@pytest.mark.parametrize("field", [None, "amount"])
def test_validation_error_optional_field_preserved(field: str | None) -> None:
    """Keep the display message and optional field available to callers."""
    error = (
        ValidationError("Enter an amount.")
        if field is None
        else ValidationError("Enter an amount.", field)
    )
    assert error.field == field
    assert str(error) == "Enter an amount."
