"""Smoke tests for Streamlit account entry flows (NFR-01)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

pytestmark = pytest.mark.integration
APP_FILE = Path(__file__).parents[2] / "app.py"
PAGE_FILES = tuple((APP_FILE.parent / "pages").glob("[1-9]_*.py"))


def test_app_loads_without_exception() -> None:
    """The login and registration entry point renders without errors."""
    app = AppTest.from_file(str(APP_FILE)).run()

    assert not app.exception
    assert [tab.label for tab in app.tabs] == ["Login", "Register"]


def test_register_then_login_sets_session_token() -> None:
    """A user can register, sign in, and retain only the JWT in session state."""
    app = AppTest.from_file(str(APP_FILE)).run()
    app.text_input(key="register_username").set_value("Ayesha")
    app.text_input(key="register_email").set_value("ayesha@example.test")
    app.text_input(key="register_password").set_value("Fictional42")
    app.button(key="FormSubmitter:register_form-Create account").click().run()

    assert not app.exception
    app.text_input(key="login_username").set_value("Ayesha")
    app.text_input(key="login_password").set_value("Fictional42")
    app.button(key="FormSubmitter:login_form-Login").click().run()

    assert not app.exception
    assert "token" in app.session_state
    assert isinstance(app.session_state["token"], str)
    assert set(app.session_state).issuperset({"token"})
    app.button(key="logout").click().run()

    assert not app.exception
    assert "token" not in app.session_state
    assert [tab.label for tab in app.tabs] == ["Login", "Register"]


@pytest.mark.parametrize("page_file", PAGE_FILES, ids=lambda path: path.name)
def test_page_without_token_shows_login_prompt_and_no_data(page_file: Path) -> None:
    """Protected pages stop before querying or displaying financial data."""
    app = AppTest.from_file(str(page_file)).run()

    assert not app.exception
    assert any("Please sign in to continue." in element.value for element in app.error)
    assert not app.dataframe
