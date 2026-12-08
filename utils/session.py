"""Session management, navigation constants, and role-based guards."""

import streamlit as st

from database.auth_queries import get_user_by_id

# Navigation page constants (with icons)
PAGE_DASHBOARD = "🏠 Dashboard"
PAGE_CHATBOT = "💬 AI Healthcare Chat"
PAGE_ANALYZER = "📄 Medical Report Analyzer"
PAGE_SYMPTOMS = "🩺 Symptom Assistant"
PAGE_TIPS = "💡 Health Tips"
PAGE_HISTORY = "🗂️ Report History"
PAGE_CHAT_HISTORY = "📜 Chat History"
PAGE_PROFILE = "👤 User Profile"
PAGE_SETTINGS = "⚙️ Account Settings"
PAGE_ADMIN = "🛡️ Admin Dashboard"

USER_NAV_PAGES = [
    PAGE_DASHBOARD,
    PAGE_CHATBOT,
    PAGE_ANALYZER,
    PAGE_SYMPTOMS,
    PAGE_TIPS,
    PAGE_HISTORY,
    PAGE_CHAT_HISTORY,
    PAGE_PROFILE,
    PAGE_SETTINGS,
]


def get_nav_pages() -> list[str]:
    """Return navigation pages visible to the current user (admin page for admins only)."""
    pages = list(USER_NAV_PAGES)
    if is_admin():
        pages.append(PAGE_ADMIN)
    return pages


def init_session_state() -> None:
    """Initialize default authentication and navigation keys in st.session_state."""
    defaults = {
        "authenticated": False,
        "user": None,
        "current_page": PAGE_DASHBOARD,
        "sidebar_nav": PAGE_DASHBOARD,
        "auth_notice": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def login_user(user_data: dict) -> None:
    """Store the authenticated user profile in session state."""
    st.session_state["authenticated"] = True
    st.session_state["user"] = user_data
    st.session_state["current_page"] = PAGE_DASHBOARD
    st.session_state["sidebar_nav"] = PAGE_DASHBOARD
    st.session_state["auth_notice"] = None


def refresh_session_user(user_data: dict) -> None:
    """Update the logged-in user dictionary after a profile edit."""
    st.session_state["user"] = user_data


def set_current_page(page_name: str) -> None:
    """Switch the active page cleanly (safe for button on_click callbacks)."""
    st.session_state["current_page"] = page_name
    st.session_state["sidebar_nav"] = page_name


def logout_user(notice: str = "You have been logged out safely.") -> None:
    """Clear user session data and transient sensitive state cleanly."""
    st.session_state["authenticated"] = False
    st.session_state["user"] = None
    st.session_state["current_page"] = PAGE_DASHBOARD
    st.session_state["sidebar_nav"] = PAGE_DASHBOARD
    st.session_state["auth_notice"] = notice
    for transient_key in (
        "report_analysis_result",
        "symptom_analysis_result",
        "confirm_delete_report_id",
        "confirm_clear_chat",
        "confirm_clear_chat_history",
    ):
        st.session_state.pop(transient_key, None)


def is_authenticated() -> bool:
    """Return True if a user is currently logged in."""
    return bool(
        st.session_state.get("authenticated")
        and isinstance(st.session_state.get("user"), dict)
    )


def get_current_user() -> dict | None:
    """Return the logged-in user dictionary, or None if logged out."""
    if not is_authenticated():
        return None
    return st.session_state.get("user")


def require_authentication() -> dict:
    """Guard protected pages against unauthorized access and return current user."""
    user = get_current_user()
    if user is None:
        st.warning("🔒 Please log in to access this page.")
        st.stop()
    return user


def has_role(required_role: str) -> bool:
    """Return True if the logged-in user has the given role."""
    user = get_current_user()
    if user is None:
        return False
    return user.get("role") == required_role


def is_admin() -> bool:
    """Return True if the logged-in user has the 'admin' role."""
    return has_role("admin")


def require_admin() -> dict:
    """Guard admin-only pages against non-admin or deactivated access."""
    user = require_authentication()
    live_user = get_user_by_id(user["id"])
    if live_user is None or not live_user.get("is_active") or live_user.get("role") != "admin":
        st.error("🚫 Unauthorized: Administrator privileges are required to view this page.")
        st.stop()
    refresh_session_user(live_user)
    return live_user
