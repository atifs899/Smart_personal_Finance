"""Create and maintain weekly/monthly budgets and savings targets."""

from contextlib import closing

import streamlit as st

from finance import clock
from finance.domain.money import from_minor
from finance.errors import AppError
from finance.models.enums import PeriodType
from finance.services import budget_service, category_service
from finance.ui_helpers.formatting import money, percent
from finance.ui_helpers.session import get_db_connection, get_settings, require_auth

ctx = require_auth()
st.title("Budgets")
settings = get_settings()
period_type = st.selectbox(
    "Budget period", list(PeriodType), format_func=lambda value: value.value.title()
)
selected_date = st.date_input("Period containing", value=clock.today())

try:
    with closing(get_db_connection()) as conn:
        categories = category_service.list_categories(ctx, conn)
        budgets = budget_service.list_budgets(ctx, conn, period_type, selected_date)
        statuses = budget_service.get_budget_status(ctx, conn, period_type, selected_date)
except AppError as error:
    st.error(str(error))
    st.stop()

expense_categories = [category for category in categories if category.kind.value == "EXPENSE"]
category_names = {category.id: category.name for category in expense_categories}
category_options = [None, *category_names]


def category_label(value: int | None) -> str:
    """Return a display label for an overall or category budget."""
    return "Overall" if value is None else category_names[value]


with st.expander("Create budget", expanded=False):
    with st.form("create_budget"):
        new_category_id = st.selectbox(
            "Scope", category_options, format_func=category_label, key="new_budget_category"
        )
        new_allocated = st.text_input("Allocated amount", placeholder="0.00")
        new_savings_target = st.text_input(
            "Savings target (overall budget only)", placeholder="Optional"
        )
        create_submitted = st.form_submit_button("Create budget")
    if create_submitted:
        try:
            with closing(get_db_connection()) as conn:
                budget_service.create_budget(
                    ctx,
                    conn,
                    period_type,
                    selected_date,
                    new_allocated,
                    category_id=new_category_id,
                    savings_target=new_savings_target or None,
                )
            st.success("Budget created.")
        except AppError as error:
            st.error(str(error))

st.subheader("Utilization and status")
status_by_id = {result.budget.id: result for result in statuses}
if not budgets:
    st.info("No budgets are set for this period.")
for budget in budgets:
    result = status_by_id[budget.id]
    label = category_label(budget.category_id)
    allocated = from_minor(budget.allocated_minor)
    utilization = result.evaluation.utilization_pct
    status_text = (
        f"{label}: {result.evaluation.status.value} · "
        f"{money(result.spent, settings.currency)} of {money(allocated, settings.currency)}"
    )
    if utilization is not None:
        st.progress(
            min(float(utilization / 100), 1.0), text=f"{status_text} ({percent(utilization)})"
        )
    elif result.evaluation.status.value in {"WARNING", "EXCEEDED"}:
        st.warning(status_text)
    else:
        st.info(status_text)
    if result.savings_progress_pct is not None:
        st.caption(f"Savings target progress: {percent(result.savings_progress_pct)}")

if budgets:
    budget_ids = [budget.id for budget in budgets]
    selected_id = st.selectbox(
        "Budget to edit or delete",
        budget_ids,
        format_func=lambda value: category_label(
            next(item.category_id for item in budgets if item.id == value)
        ),
    )
    selected = next(item for item in budgets if item.id == selected_id)
    with st.expander("Edit selected budget"):
        with st.form("edit_budget"):
            edit_category_id = st.selectbox(
                "Scope",
                category_options,
                index=category_options.index(selected.category_id),
                format_func=category_label,
            )
            edit_allocated = st.text_input(
                "Allocated amount", value=str(from_minor(selected.allocated_minor))
            )
            current_target = (
                str(from_minor(selected.savings_target_minor))
                if selected.savings_target_minor is not None
                else ""
            )
            edit_savings_target = st.text_input(
                "Savings target (overall budget only)", value=current_target
            )
            edit_submitted = st.form_submit_button("Save budget")
        if edit_submitted:
            try:
                with closing(get_db_connection()) as conn:
                    budget_service.update_budget(
                        ctx,
                        conn,
                        selected.id,
                        period_type,
                        selected.period_start,
                        edit_allocated,
                        category_id=edit_category_id,
                        savings_target=edit_savings_target or None,
                    )
                st.success("Budget updated.")
            except AppError as error:
                st.error(str(error))

    with st.form("delete_budget"):
        delete_confirmed = st.checkbox("I confirm that I want to delete this budget.")
        delete_submitted = st.form_submit_button("Delete selected budget")
    if delete_submitted:
        if not delete_confirmed:
            st.warning("Confirm the deletion before continuing.")
        else:
            try:
                with closing(get_db_connection()) as conn:
                    budget_service.delete_budget(ctx, conn, selected.id)
                st.success("Budget deleted.")
            except AppError as error:
                st.error(str(error))
