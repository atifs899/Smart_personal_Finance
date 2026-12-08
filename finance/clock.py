"""System clocks for local calendar dates and UTC timestamps (R10)."""

from datetime import UTC, date, datetime


def today() -> date:
    """Return today's date in the local calendar (BR-02)."""
    return date.today()


def now_utc() -> datetime:
    """Return a timezone-aware UTC timestamp (BR-16)."""
    return datetime.now(UTC)
