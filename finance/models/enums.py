"""Values shared by the database and domain rules."""

from enum import StrEnum


class TxnType(StrEnum):
    """Category kind or transaction direction (BR-03)."""

    INCOME = "INCOME"
    EXPENSE = "EXPENSE"


class PeriodType(StrEnum):
    """Supported budget frequencies (BR-09)."""

    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
