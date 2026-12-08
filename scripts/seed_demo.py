"""Rebuild the deterministic fictional demonstration database through services (PRD §10)."""

import argparse
from contextlib import closing
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from sqlite3 import Connection

from finance.config import Settings, load_settings
from finance.db.connection import get_connection
from finance.db.init_db import init_db
from finance.models.enums import PeriodType, TxnType
from finance.models.records import Category
from finance.security.authorization import AuthContext
from finance.services import auth_service, budget_service, category_service, transaction_service

DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "demo.db"
DEMO_PASSWORD = "DemoFinance42!"
SEED_DATE = date(2026, 12, 8)
SEED_NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
CENT = Decimal("0.01")
EXPENSE_DAYS = {
    "Food": 2,
    "Transport": 5,
    "Rent": 7,
    "Utilities": 10,
    "Entertainment": 13,
    "Health": 16,
    "Education": 19,
    "Shopping": 22,
}


@dataclass(frozen=True)
class DemoProfile:
    """Fixed fictional values used to build one demo account (PRD §10)."""

    username: str
    email: str
    salary: Decimal
    irregular_income: Decimal
    savings_target: Decimal
    expenses: dict[str, Decimal]


def _scaled(amount: Decimal, factor: Decimal) -> Decimal:
    """Keep scaled seed values within the service's two-decimal money contract (BR-01)."""
    return (amount * factor).quantize(CENT)


PROFILES = (
    DemoProfile(
        "demo_ayesha",
        "ayesha@example.test",
        Decimal("2800.00"),
        Decimal("150.00"),
        Decimal("500.00"),
        {
            "Food": Decimal("80.00"),
            "Transport": Decimal("40.00"),
            "Rent": Decimal("600.00"),
            "Utilities": Decimal("70.00"),
            "Entertainment": Decimal("35.00"),
            "Health": Decimal("25.00"),
            "Education": Decimal("50.00"),
            "Shopping": Decimal("45.00"),
        },
    ),
    DemoProfile(
        "demo_bilal",
        "bilal@example.test",
        Decimal("3500.00"),
        Decimal("300.00"),
        Decimal("800.00"),
        {
            "Food": Decimal("120.00"),
            "Transport": Decimal("60.00"),
            "Rent": Decimal("800.00"),
            "Utilities": Decimal("100.00"),
            "Entertainment": Decimal("45.00"),
            "Health": Decimal("40.00"),
            "Education": Decimal("80.00"),
            "Shopping": Decimal("80.00"),
        },
    ),
)


def _category_map(ctx: AuthContext, conn: Connection) -> dict[tuple[TxnType, str], Category]:
    """Index the authenticated user's service-provided categories."""
    return {
        (category.kind, category.name): category
        for category in category_service.list_categories(ctx, conn)
    }


def _add_transaction(
    ctx: AuthContext,
    conn: Connection,
    categories: dict[tuple[TxnType, str], Category],
    name: str,
    txn_type: TxnType,
    amount: Decimal,
    txn_date: date,
    description: str,
) -> None:
    """Create one deterministic transaction through the transaction service (FR-03)."""
    category = categories[(txn_type, name)]
    transaction_service.create_transaction(
        ctx,
        conn,
        category.id,
        txn_type,
        amount,
        txn_date,
        description,
        today=SEED_DATE,
        now=SEED_NOW,
    )


def _seed_month(
    ctx: AuthContext,
    conn: Connection,
    categories: dict[tuple[TxnType, str], Category],
    profile: DemoProfile,
    month: int,
) -> None:
    """Create eight category expenses, salary, and irregular income for one month."""
    factor = Decimal(100 + (month - 8) * 2) / 100
    for name, base_amount in profile.expenses.items():
        _add_transaction(
            ctx,
            conn,
            categories,
            name,
            TxnType.EXPENSE,
            _scaled(base_amount, factor),
            date(2026, month, EXPENSE_DAYS[name]),
            f"Fictional {name.lower()} expense",
        )
    _add_transaction(
        ctx,
        conn,
        categories,
        "Salary",
        TxnType.INCOME,
        profile.salary,
        date(2026, month, 1),
        "Monthly salary",
    )
    _add_transaction(
        ctx,
        conn,
        categories,
        "Freelance",
        TxnType.INCOME,
        _scaled(profile.irregular_income, factor),
        date(2026, month, 24),
        "Irregular freelance income",
    )


def _seed_december(
    ctx: AuthContext,
    conn: Connection,
    categories: dict[tuple[TxnType, str], Category],
    profile: DemoProfile,
) -> None:
    """Add two early-December records for the selected demo account."""
    _add_transaction(
        ctx,
        conn,
        categories,
        "Food",
        TxnType.EXPENSE,
        profile.expenses["Food"],
        date(2026, 12, 2),
        "Fictional early-December food expense",
    )
    _add_transaction(
        ctx,
        conn,
        categories,
        "Freelance",
        TxnType.INCOME,
        profile.irregular_income,
        date(2026, 12, 5),
        "Early-December freelance income",
    )


def _seed_budgets(
    ctx: AuthContext,
    conn: Connection,
    categories: dict[tuple[TxnType, str], Category],
    profile: DemoProfile,
) -> None:
    """Create November overall, status-covering category, and weekly budgets (FR-05, FR-07)."""
    november_factor = Decimal("1.06")
    november_expenses = {
        name: _scaled(amount, november_factor) for name, amount in profile.expenses.items()
    }
    budget_service.create_budget(
        ctx,
        conn,
        PeriodType.MONTHLY,
        date(2026, 11, 1),
        _scaled(sum(november_expenses.values()), Decimal("1.5")),
        savings_target=profile.savings_target,
        now=SEED_NOW,
    )
    category_allocations = (
        ("Food", _scaled(november_expenses["Food"], Decimal("1.25"))),
        ("Transport", _scaled(november_expenses["Transport"], Decimal("2"))),
        ("Shopping", _scaled(november_expenses["Shopping"], Decimal("0.5"))),
    )
    for name, allocated in category_allocations:
        budget_service.create_budget(
            ctx,
            conn,
            PeriodType.MONTHLY,
            date(2026, 11, 1),
            allocated,
            category_id=categories[(TxnType.EXPENSE, name)].id,
            now=SEED_NOW,
        )


def _seed_weekly_budget(
    ctx: AuthContext,
    conn: Connection,
    categories: dict[tuple[TxnType, str], Category],
    profile: DemoProfile,
) -> None:
    """Create the shared demo's representative weekly category budget (PRD §10)."""
    budget_service.create_budget(
        ctx,
        conn,
        PeriodType.WEEKLY,
        date(2026, 11, 25),
        _scaled(profile.expenses["Food"], Decimal("2")),
        category_id=categories[(TxnType.EXPENSE, "Food")].id,
        now=SEED_NOW,
    )


def _seed_account(conn: Connection, settings: Settings, profile: DemoProfile) -> None:
    """Register, authenticate, and seed one fictional user through services."""
    auth_service.register(
        conn, settings, profile.username, profile.email, DEMO_PASSWORD, now=SEED_NOW
    )
    token, _ = auth_service.login(conn, settings, profile.username, DEMO_PASSWORD, now=SEED_NOW)
    ctx = auth_service.authenticate(conn, settings, token, now=SEED_NOW)
    categories = _category_map(ctx, conn)
    for month in range(8, 12):
        _seed_month(ctx, conn, categories, profile, month)
    _seed_december(ctx, conn, categories, profile)
    _seed_budgets(ctx, conn, categories, profile)
    if profile.username == PROFILES[0].username:
        _seed_weekly_budget(ctx, conn, categories, profile)


def seed_demo(db_path: str | Path = DEFAULT_DB_PATH, settings: Settings | None = None) -> None:
    """Rebuild the requested database with fixed fictional data through services (PRD §10)."""
    configured = settings or load_settings()
    target = Path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
    init_db(target)
    with closing(get_connection(target)) as conn:
        for profile in PROFILES:
            _seed_account(conn, configured, profile)


def main() -> None:
    """Rebuild the default demo database or an explicitly selected path (PRD §10)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db-path", type=Path, default=DEFAULT_DB_PATH)
    args = parser.parse_args()
    seed_demo(args.db_path)
    print("Seeded fictional demo data.")
    print("FICTIONAL / DEMO ONLY")
    print(f"{PROFILES[0].username} ({PROFILES[0].email})")
    print(f"{PROFILES[1].username} ({PROFILES[1].email})")
    print(f"Password (both accounts): {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
