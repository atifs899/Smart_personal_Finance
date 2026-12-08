from datetime import UTC, date

import pytest

from finance.clock import now_utc, today

pytestmark = pytest.mark.unit


def test_today_local_calendar_returns_date() -> None:
    """Read a plain local date, including when the test straddles midnight."""
    before = date.today()
    result = today()
    assert type(result) is date
    assert before <= result <= date.today()


def test_now_utc_current_time_returns_aware_datetime() -> None:
    """The UTC clock includes an explicit timezone."""
    assert now_utc().tzinfo is UTC
