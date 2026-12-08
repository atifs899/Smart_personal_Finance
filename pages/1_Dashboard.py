"""Current-month totals, budget warnings and recent transactions."""

from contextlib import closing

import streamlit as st

from finance import clock
from finance.domain.money import from_minor
from finance.domain.periods import month_period
from finance.errors import AppError
from finance.models.enums import PeriodType
from finance.services import budget_service, category_service, summary_service, transaction_service
from finance.ui_helpers.formatting import format_date, money, percent
from finance.ui_helpers.session import get_db_connection, get_settings, require_auth

ctx = require_auth()
st.title("Dashboard")
settings = get_settings()
period = month_period(clock.today())

try:
    with closing(get_db_connection()) as conn:
        summary = summary_service.get_summary(ctx, conn, period)
        budgets = budget_service.get_budget_status(ctx, conn, PeriodType.MONTHLY, clock.today())
        recent = transaction_service.list_transactions(
            ctx, conn, start=period.start, end=period.end
        )[:5]
        categories = category_service.list_categories(ctx, conn)
except AppError as error:
    st.error(str(error))
    st.stop()

columns = st.columns(4)
columns[0].metric("Income", money(summary.total_income, settings.currency))
columns[1].metric("Expenses", money(summary.total_expense, settings.currency))
columns[2].metric("Net balance", money(summary.net_balance, settings.currency))
rate = summary.savings_rate * 100 if summary.savings_rate is not None else None
columns[3].metric("Savings rate", percent(rate))

st.subheader("Monthly budget status")
category_names = {category.id: category.name for category in categories}
if not budgets:
    st.info("No monthly budgets are set for this month.")
for result in budgets:
    label = (
        "Overall"
        if result.budget.category_id is None
        else category_names[result.budget.category_id]
    )
    allocated = from_minor(result.budget.allocated_minor)
    utilization = result.evaluation.utilization_pct
    status_text = (
        f"{label}: {result.evaluation.status.value} · "
        f"{money(result.spent, settings.currency)} of "
        f"{money(allocated, settings.currency)}"
    )
    if utilization is not None:
        st.progress(
            min(float(utilization / 100), 1.0), text=f"{status_text} ({percent(utilization)})"
        )
    elif result.evaluation.status.value in {"WARNING", "EXCEEDED"}:
        st.warning(status_text)
    else:
        st.info(status_text)
    if result.evaluation.status.value in {"WARNING", "EXCEEDED"}:
        st.warning(f"{label} budget is {result.evaluation.status.value.lower()}.")

st.subheader("Recent transactions")
if recent:
    st.dataframe(
        [
            {
                "Date": format_date(item.txn_date),
                "Type": item.type.value.title(),
                "Category": category_names[item.category_id],
                "Amount": money(from_minor(item.amount_minor), settings.currency),
                "Description": item.description or "",
            }
            for item in recent
        ],
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No transactions recorded this month.")
