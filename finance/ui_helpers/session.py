"""Streamlit session and per-rerun authenticated database helpers (FR-02)."""

from contextlib import closing
from sqlite3 import Connection

import streamlit as st

from finance.config import Settings, load_settings
from finance.db.connection import get_connection
from finance.db.init_db import init_db
from finance.errors import AppError
from finance.security.authorization import AuthContext
from finance.services import auth_service

_TOKEN_KEY = "token"


def get_settings() -> Settings:
    """Load validated application settings (R1)."""
    return load_settings()


def get_db_connection() -> Connection:
    """Initialize the configured database and return a caller-owned connection (NFR-05)."""
    settings = get_settings()
    init_db(settings.db_path)
    return get_connection(settings.db_path)


def require_auth() -> AuthContext:
    """Validate the stored token on every page rerun or stop at the login prompt (FR-02)."""
    token = st.session_state.get(_TOKEN_KEY)
    try:
        if not isinstance(token, str) or not token:
            raise AppError("Please sign in to continue.")
        with closing(get_db_connection()) as conn:
            return auth_service.authenticate(conn, get_settings(), token)
    except AppError as error:
        st.session_state.pop(_TOKEN_KEY, None)
        st.error(str(error) if token else "Please sign in to continue.")
        st.info("Sign in from the Home page, then return to this page.")
        st.stop()
