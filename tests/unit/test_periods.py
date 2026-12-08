from datetime import date, datetime

import pytest

from finance.domain.periods import (
    Period,
    budget_period_start,
    custom_period,
    day_period,
    month_period,
    parse_date,
    transaction_date,
    week_period,
)
from finance.errors import ValidationError
from finance.models.enums import PeriodType

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "value",
    ["1999-12-31", "", "20260202", "2026-02-29", "2026-W01-1", "2026-2-1", datetime(2026, 1, 1)],
)
def test_date_invalid_rejected(value: str | date) -> None:
    """Accept only plain calendar dates in the supported range."""
    with pytest.raises(ValidationError):
        parse_date(value)


def test_transaction_date_boundaries_enforced() -> None:
    """Accept the minimum and today, reject tomorrow (BR-02)."""
    today = date(2026, 1, 1)
    assert transaction_date("2000-01-01", today=today) == date(2000, 1, 1)
    assert transaction_date(today, today=today) == today
    with pytest.raises(ValidationError):
        transaction_date("2026-01-02", today=today)


@pytest.mark.parametrize("day", [date(2025, 12, 29), date(2026, 1, 1), date(2026, 1, 4)])
def test_week_year_rollover_inclusive(day: date) -> None:
    """Monday and Sunday share a period across the year boundary."""
    assert week_period(day) == Period(date(2025, 12, 29), date(2026, 1, 4))
    assert budget_period_start(PeriodType.WEEKLY, day) == date(2025, 12, 29)


@pytest.mark.parametrize(("year", "last"), [(2024, 29), (2025, 28)])
def test_month_february_correct_bounds(year: int, last: int) -> None:
    """Select the proper last day in standard and leap years."""
    day = date(year, 2, last)
    assert month_period(day) == Period(date(year, 2, 1), day)
    assert budget_period_start(PeriodType.MONTHLY, day) == date(year, 2, 1)


def test_custom_period_single_day_and_reversed_bounds_checked() -> None:
    """One day is valid and reversed bounds fail."""
    day = date(2026, 1, 1)
    assert custom_period(day, day) == day_period(day) == Period(day, day)
    with pytest.raises(ValidationError):
        custom_period(day, date(2025, 12, 31))
