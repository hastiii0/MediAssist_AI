"""Streamlit AppTest smoke tests verifying unauthenticated and authenticated page flows."""

from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from database.auth_queries import authenticate_user, create_user
from database.db import init_db
from utils.session import USER_NAV_PAGES

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_unauthenticated_landing_page_renders(tmp_path: Path):
    test_db = tmp_path / "ui_landing_test.db"
    init_db(test_db)
    with patch("database.db.DB_PATH", test_db), patch("database.admin_queries.DB_PATH", test_db):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.run()
        assert not at.exception


def test_authenticated_user_can_visit_all_user_pages_and_not_admin(tmp_path: Path):
    test_db = tmp_path / "ui_test.db"
    init_db(test_db)
    create_user("UI Tester", "uitester@example.com", "TestPass1", role="user", db_path=test_db)
    ok, user, _ = authenticate_user("uitester@example.com", "TestPass1", db_path=test_db)
    assert ok and user is not None

    with patch("database.db.DB_PATH", test_db), patch("database.admin_queries.DB_PATH", test_db):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.session_state["authenticated"] = True
        at.session_state["user"] = user
        at.run()
        assert not at.exception

        # Admin Dashboard option must NOT appear for normal users
        nav_options = at.sidebar.radio[0].options
        assert all("Admin Dashboard" not in opt for opt in nav_options)

        for page_name in USER_NAV_PAGES:
            at.sidebar.radio[0].set_value(page_name).run()
            assert not at.exception, f"Exception on page {page_name}: {at.exception}"


def test_admin_user_can_access_admin_dashboard(tmp_path: Path):
    test_db = tmp_path / "ui_admin_test.db"
    init_db(test_db)
    create_user("UI Admin", "uiadmin@example.com", "AdminPass1", role="admin", db_path=test_db)
    ok, admin_user, _ = authenticate_user("uiadmin@example.com", "AdminPass1", db_path=test_db)
    assert ok and admin_user is not None

    with patch("database.db.DB_PATH", test_db), patch("database.admin_queries.DB_PATH", test_db):
        at = AppTest.from_file(APP_PATH, default_timeout=10)
        at.session_state["authenticated"] = True
        at.session_state["user"] = admin_user
        at.run()
        assert not at.exception

        nav_options = at.sidebar.radio[0].options
        admin_pages = [opt for opt in nav_options if "Admin Dashboard" in opt]
        assert len(admin_pages) == 1

        at.sidebar.radio[0].set_value(admin_pages[0]).run()
        assert not at.exception
