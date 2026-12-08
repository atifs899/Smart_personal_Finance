"""Streamlit entry point for account access and authenticated navigation."""

from contextlib import closing

import streamlit as st

from finance.errors import AppError
from finance.services import auth_service
from finance.ui_helpers.session import get_db_connection, get_settings, require_auth

st.set_page_config(page_title="Smart Personal Finance", page_icon="💰", layout="wide")
st.title("Smart Personal Finance")

if st.session_state.get("token"):
    require_auth()
    st.success("You are signed in.")
    if st.button("Log out", key="logout"):
        st.session_state.pop("token", None)
        st.rerun()
else:
    login_tab, register_tab = st.tabs(["Login", "Register"])

    with login_tab:
        with st.form("login_form"):
            login_username = st.text_input("Username", key="login_username")
            login_password = st.text_input("Password", type="password", key="login_password")
            login_submitted = st.form_submit_button("Login")
        if login_submitted:
            try:
                with closing(get_db_connection()) as conn:
                    token, _ = auth_service.login(
                        conn, get_settings(), login_username, login_password
                    )
                st.session_state["token"] = token
                st.rerun()
            except AppError as error:
                st.error(str(error))

    with register_tab:
        with st.form("register_form"):
            register_username = st.text_input("Username", key="register_username")
            register_email = st.text_input("Email", key="register_email")
            register_password = st.text_input("Password", type="password", key="register_password")
            register_submitted = st.form_submit_button("Create account")
        if register_submitted:
            try:
                with closing(get_db_connection()) as conn:
                    auth_service.register(
                        conn,
                        get_settings(),
                        register_username,
                        register_email,
                        register_password,
                    )
                st.success("Account created. Sign in with your new credentials.")
            except AppError as error:
                st.error(str(error))
