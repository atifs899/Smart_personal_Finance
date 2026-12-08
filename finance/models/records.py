"""Typed SQLite records (PRD §4)."""

from dataclasses import dataclass, field
from datetime import date, datetime

from finance.models.enums import PeriodType, TxnType


@dataclass(frozen=True)
class User:
    """Persisted user record (PRD §4)."""

    id: int
    username: str
    email: str
    password_hash: str = field(repr=False)
    role: str
    created_at: datetime


@dataclass(frozen=True)
class PublicUser:
    """Account fields safe to return after registration or login (FR-01)."""

    id: int
    username: str
    email: str
    role: str
    created_at: datetime


@dataclass(frozen=True)
class Category:
    """Persisted category record (PRD §4)."""

    id: int
    user_id: int
    name: str
    kind: TxnType
    created_at: datetime


@dataclass(frozen=True)
class Transaction:
    """Persisted transaction record (PRD §4)."""

    id: int
    user_id: int
    category_id: int
    type: TxnType
    amount_minor: int
    txn_date: date
    description: str | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class Budget:
    """Persisted budget record (PRD §4)."""

    id: int
    user_id: int
    period_type: PeriodType
    period_start: date
    category_id: int | None
    allocated_minor: int
    savings_target_minor: int | None
    created_at: datetime
    updated_at: datetime
