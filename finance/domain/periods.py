"""Local calendar dates and inclusive periods (BR-02, BR-07)."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from finance import clock
from finance.errors import ValidationError
from finance.models.enums import PeriodType


def parse_date(value: str | date) -> date:
    """Accept a plain date or exact YYYY-MM-DD, starting at 2000-01-01 (BR-02)."""
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise ValidationError("Use a date in YYYY-MM-DD format.", "date") from None
        if parsed.isoformat() != value:
            raise ValidationError("Use a date in YYYY-MM-DD format.", "date")
        value = parsed
    if isinstance(value, datetime) or not isinstance(value, date) or value < date(2000, 1, 1):
        raise ValidationError("Enter a calendar date on or after 2000-01-01.", "date")
    return value


def transaction_date(value: str | date, *, today: date | None = None) -> date:
    """Validate a transaction date against the supplied local day (BR-02)."""
    day = parse_date(value)
    if day > (today if today is not None else clock.today()):
        raise ValidationError("Transaction date cannot be in the future.", "date")
    return day


@dataclass(frozen=True)
class Period:
    """Inclusive calendar interval (BR-07)."""

    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValidationError("Start date must be on or before end date.", "period")


def day_period(day: date) -> Period:
    """Return the single selected day (BR-07)."""
    day = parse_date(day)
    return Period(day, day)


def week_period(day: date) -> Period:
    """Return the Monday through Sunday containing the selected date (BR-07)."""
    day = parse_date(day)
    start = day - timedelta(days=day.weekday())
    try:
        return Period(start, start + timedelta(days=6))
    except OverflowError:
        raise ValidationError("Week end exceeds the calendar range.", "period") from None


def month_period(day: date) -> Period:
    """Return the first through last day of the selected month (BR-07)."""
    day = parse_date(day)
    return Period(day.replace(day=1), day.replace(day=monthrange(day.year, day.month)[1]))


def custom_period(start: date, end: date) -> Period:
    """Validate both endpoints of an inclusive custom period (BR-07)."""
    return Period(parse_date(start), parse_date(end))


def budget_period_start(period_type: PeriodType, day: date) -> date:
    """Normalize a budget date to Monday or the first of the month (BR-09)."""
    day = parse_date(day)
    if period_type == PeriodType.WEEKLY:
        return day - timedelta(days=day.weekday())
    if period_type == PeriodType.MONTHLY:
        return day.replace(day=1)
    raise ValidationError("Choose a weekly or monthly budget.", "period_type")
