"""Add, edit and review user-owned transactions."""

from contextlib import closing

import streamlit as st

from finance import clock
from finance.domain.money import from_minor
from finance.errors import AppError
from finance.models.enums import TxnType
from finance.services import category_service, transaction_service
from finance.ui_helpers.formatting import format_date, money
from finance.ui_helpers.session import get_db_connection, get_settings, require_auth

ctx = require_auth()
st.title("Transactions")
settings = get_settings()

try:
    with closing(get_db_connection()) as conn:
        categories = category_service.list_categories(ctx, conn)
except AppError as error:
    st.error(str(error))
    st.stop()

expense_income = list(TxnType)
category_by_id = {category.id: category for category in categories}
with st.expander("Add transaction", expanded=False):
    with st.form("add_transaction"):
        txn_type = st.selectbox(
            "Type", expense_income, format_func=lambda value: value.value.title()
        )
        eligible = [category for category in categories if category.kind == txn_type]
        category_id = st.selectbox(
            "Category",
            [category.id for category in eligible],
            format_func=lambda value: category_by_id[value].name,
        )
        amount = st.text_input("Amount", placeholder="0.00")
        txn_date = st.date_input("Date", value=clock.today())
        description = st.text_input("Description")
        submitted = st.form_submit_button("Add transaction")
    if submitted:
        try:
            with closing(get_db_connection()) as conn:
                transaction_service.create_transaction(
                    ctx, conn, category_id, txn_type, amount, txn_date, description or None
                )
            st.success("Transaction added.")
        except AppError as error:
            st.error(str(error))

st.subheader("Filter transactions")
filter_columns = st.columns(4)
start = filter_columns[0].date_input("From", value=None, key="filter_start")
end = filter_columns[1].date_input("To", value=None, key="filter_end")
filter_type = filter_columns[2].selectbox(
    "Type",
    [None, *expense_income],
    format_func=lambda value: value.value.title() if value else "All",
)
filter_category = filter_columns[3].selectbox(
    "Category",
    [None, *[category.id for category in categories]],
    format_func=lambda value: category_by_id[value].name if value else "All",
)

try:
    with closing(get_db_connection()) as conn:
        transactions = transaction_service.list_transactions(
            ctx, conn, start=start, end=end, type=filter_type, category_id=filter_category
        )
except AppError as error:
    st.error(str(error))
    transactions = []

st.dataframe(
    [
        {
            "Date": format_date(txn.txn_date),
            "Type": txn.type.value.title(),
            "Category": category_by_id[txn.category_id].name,
            "Amount": money(from_minor(txn.amount_minor), settings.currency),
            "Description": txn.description or "",
        }
        for txn in transactions
    ],
    use_container_width=True,
    hide_index=True,
)

if transactions:
    transaction_ids = [txn.id for txn in transactions]
    transactions_by_id = {txn.id: txn for txn in transactions}
    chosen_id = st.selectbox(
        "Transaction to edit or delete",
        transaction_ids,
        format_func=lambda value: (
            f"{format_date(transactions_by_id[value].txn_date)} · "
            f"{category_by_id[transactions_by_id[value].category_id].name}"
        ),
    )
    selected = transactions_by_id[chosen_id]
    with st.expander("Edit selected transaction"):
        eligible = [category for category in categories if category.kind == selected.type]
        with st.form("edit_transaction"):
            edit_category = st.selectbox(
                "Category",
                [category.id for category in eligible],
                index=next(
                    i for i, category in enumerate(eligible) if category.id == selected.category_id
                ),
                format_func=lambda value: category_by_id[value].name,
            )
            edit_amount = st.text_input("Amount", value=str(from_minor(selected.amount_minor)))
            edit_date = st.date_input("Date", value=selected.txn_date)
            edit_description = st.text_input("Description", value=selected.description or "")
            save_edit = st.form_submit_button("Save changes")
        if save_edit:
            try:
                with closing(get_db_connection()) as conn:
                    transaction_service.update_transaction(
                        ctx,
                        conn,
                        selected.id,
                        edit_category,
                        selected.type,
                        edit_amount,
                        edit_date,
                        edit_description or None,
                    )
                st.success("Transaction updated.")
            except AppError as error:
                st.error(str(error))

    with st.form("delete_transaction"):
        confirmed = st.checkbox("I confirm that I want to delete this transaction.")
        delete_submitted = st.form_submit_button("Delete selected transaction")
    if delete_submitted:
        if not confirmed:
            st.warning("Confirm the deletion before continuing.")
        else:
            try:
                with closing(get_db_connection()) as conn:
                    transaction_service.delete_transaction(ctx, conn, selected.id)
                st.success("Transaction deleted.")
            except AppError as error:
                st.error(str(error))

st.divider()
st.subheader("Categories")
with st.expander("Add category"):
    with st.form("add_category"):
        new_category_name = st.text_input("Category name", key="new_category_name")
        new_category_kind = st.selectbox(
            "Category type", expense_income, format_func=lambda value: value.value.title()
        )
        add_category = st.form_submit_button("Add category")
    if add_category:
        try:
            with closing(get_db_connection()) as conn:
                category_service.create_category(ctx, conn, new_category_name, new_category_kind)
            st.success("Category added.")
        except AppError as error:
            st.error(str(error))

if categories:
    with st.expander("Rename category"):
        rename_id = st.selectbox(
            "Category to rename",
            [category.id for category in categories],
            format_func=lambda value: category_by_id[value].name,
        )
        with st.form("rename_category"):
            rename_value = st.text_input(
                "New name", value=category_by_id[rename_id].name, key="rename_category_name"
            )
            rename_submitted = st.form_submit_button("Rename category")
        if rename_submitted:
            try:
                with closing(get_db_connection()) as conn:
                    category_service.update_category(ctx, conn, rename_id, name=rename_value)
                st.success("Category renamed.")
            except AppError as error:
                st.error(str(error))

    with st.form("delete_category"):
        delete_category_id = st.selectbox(
            "Category to delete",
            [category.id for category in categories],
            format_func=lambda value: category_by_id[value].name,
        )
        category_confirmed = st.checkbox("I confirm that I want to delete this category.")
        delete_category_submitted = st.form_submit_button("Delete category")
    if delete_category_submitted:
        if not category_confirmed:
            st.warning("Confirm the deletion before continuing.")
        else:
            try:
                with closing(get_db_connection()) as conn:
                    category_service.delete_category(ctx, conn, delete_category_id)
                st.success("Category deleted.")
            except AppError as error:
                st.error(str(error))
