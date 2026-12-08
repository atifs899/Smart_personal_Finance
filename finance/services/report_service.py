"""Authenticated CSV export for transaction reports (FR-11, BR-13)."""

import csv
from io import StringIO
from sqlite3 import Connection

from finance.domain.periods import Period
from finance.errors import ValidationError
from finance.security.authorization import AuthContext
from finance.services import category_service, transaction_service


def export_transactions_csv(
    ctx: AuthContext, conn: Connection, period: Period, currency: str
) -> str:
    """Export the owner's transactions in an inclusive period as CSV (BR-13)."""
    if not isinstance(period, Period):
        raise ValidationError("Provide a valid period.", "period")
    categories = {item.id: item.name for item in category_service.list_categories(ctx, conn)}
    transactions = transaction_service.list_transactions(
        ctx, conn, start=period.start, end=period.end
    )
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["date", "type", "category", "amount", "currency", "description"])
    for item in transactions:
        amount = f"{item.amount_minor // 100}.{item.amount_minor % 100:02d}"
        writer.writerow(
            [
                item.txn_date.isoformat(),
                item.type.value,
                categories[item.category_id],
                amount,
                currency,
                item.description or "",
            ]
        )
    return output.getvalue()
