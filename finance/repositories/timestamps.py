from datetime import UTC, datetime

from finance.errors import ValidationError


def utc_text(value: datetime) -> str:
    """Serialize an aware timestamp to the UTC text required by PRD §4."""
    if value.utcoffset() is None:
        raise ValidationError("Timestamp must include a timezone.")
    return value.astimezone(UTC).isoformat()
