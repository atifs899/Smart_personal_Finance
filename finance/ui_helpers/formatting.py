"""Small display-formatting helpers for Streamlit pages."""

from datetime import date, datetime
from decimal import Decimal

from finance.domain.money import format_money


def money(amount: Decimal, currency: str) -> str:
    """Format an exact decimal amount with its configured currency."""
    return format_money(amount, currency)


def format_date(value: date | datetime | str) -> str:
    """Format a date value consistently for tables and forms."""
    return value.isoformat()[:10]


def percent(value: Decimal | None) -> str:
    """Format an already-scaled percentage value."""
    return "N/A" if value is None else f"{value:.2f}%"
