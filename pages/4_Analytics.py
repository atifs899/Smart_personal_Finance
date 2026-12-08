"""Explore category expenses and monthly trends, with CSV export."""

from contextlib import closing
from datetime import date

import streamlit as st

from finance import clock
from finance.domain.periods import Period
from finance.errors import AppError
from finance.services import analytics_service, report_service, summary_service
from finance.ui_helpers.formatting import money
from finance.ui_helpers.session import get_db_connection, get_settings, require_auth

ctx = require_auth()
st.title("Analytics")
settings = get_settings()
today = clock.today()
start, end = st.columns(2)
period_start = start.date_input("From", value=date(today.year, 1, 1))
period_end = end.date_input("To", value=today)

try:
    period = Period(period_start, period_end)
    with closing(get_db_connection()) as conn:
        breakdown = analytics_service.get_category_breakdown(ctx, conn, period)
        trend = analytics_service.get_monthly_trend(ctx, conn, period)
        summary = summary_service.get_summary(ctx, conn, period)
        csv_content = report_service.export_transactions_csv(ctx, conn, period, settings.currency)
except AppError as error:
    st.error(str(error))
    st.stop()

st.subheader("Category breakdown")
st.metric("Period expenses", money(summary.total_expense, settings.currency))
if breakdown:
    st.bar_chart(
        [{"category": item.category.name, "amount_minor": item.amount_minor} for item in breakdown],
        x="category",
        y="amount_minor",
    )
    st.caption("Chart amounts are shown in minor currency units.")
else:
    st.info("No expenses found for this period.")

st.subheader("Monthly trend")
if trend:
    st.line_chart(
        [
            {
                "month": item.month,
                "income_minor": item.income_minor,
                "expense_minor": item.expense_minor,
            }
            for item in trend
        ],
        x="month",
        y=["income_minor", "expense_minor"],
    )
    st.caption("Chart amounts are shown in minor currency units.")
else:
    st.info("No transactions found for this period.")

st.download_button(
    "Download transactions CSV",
    data=csv_content,
    file_name="transactions.csv",
    mime="text/csv",
)
