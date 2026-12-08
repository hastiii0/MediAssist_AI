"""Main entry point for MediAssist AI."""

import html
import streamlit as st

from database.auth_queries import get_user_by_id
from database.db import init_db
from modules.admin_page import render_admin_page
from modules.chat_history_page import render_chat_history_page
from modules.chatbot_page import render_chatbot_page
from modules.dashboard_page import render_dashboard_page
from modules.health_tips_page import render_health_tips_page
from modules.history_page import render_history_page
from modules.home_page import render_home_page
from modules.profile_page import render_profile_page
from modules.report_analyzer_page import render_report_analyzer_page
from modules.settings_page import render_settings_page
from modules.symptom_page import render_symptom_page
from utils.session import (
    PAGE_ADMIN,
    PAGE_ANALYZER,
    PAGE_CHATBOT,
    PAGE_CHAT_HISTORY,
    PAGE_DASHBOARD,
    PAGE_HISTORY,
    PAGE_PROFILE,
    PAGE_SETTINGS,
    PAGE_SYMPTOMS,
    PAGE_TIPS,
    get_current_user,
    get_nav_pages,
    init_session_state,
    is_admin,
    is_authenticated,
    logout_user,
    refresh_session_user,
)
from utils.styles import (
    load_custom_css,
    render_footer,
    render_medical_disclaimer,
)

# 1. Page Configuration (must always be the first Streamlit command)
st.set_page_config(
    page_title="MediAssist AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. Initialize SQLite database & session state
init_db()
init_session_state()

# 3. Load the blue, white, and light-cyan healthcare theme
load_custom_css()

PAGE_RENDERERS = {
    PAGE_DASHBOARD: render_dashboard_page,
    PAGE_CHATBOT: render_chatbot_page,
    PAGE_ANALYZER: render_report_analyzer_page,
    PAGE_SYMPTOMS: render_symptom_page,
    PAGE_TIPS: render_health_tips_page,
    PAGE_HISTORY: render_history_page,
    PAGE_CHAT_HISTORY: render_chat_history_page,
    PAGE_PROFILE: render_profile_page,
    PAGE_SETTINGS: render_settings_page,
    PAGE_ADMIN: render_admin_page,
}


def _sync_sidebar_nav() -> None:
    """Keep current_page synchronized when the user clicks a sidebar item."""
    st.session_state["current_page"] = st.session_state["sidebar_nav"]


# Verify logged-in user is still active in SQLite
if is_authenticated():
    session_user = get_current_user()
    if session_user is not None and "id" in session_user:
        db_user = get_user_by_id(session_user["id"])
        if db_user is not None:
            if not db_user["is_active"]:
                logout_user("Your account has been deactivated. Please contact support.")
                st.rerun()
            refresh_session_user(db_user)

# 4. Sidebar: Branding, Authenticated Navigation & Logout
with st.sidebar:
    st.markdown("### 🏥 MediAssist AI")
    st.caption("Your AI-Powered Healthcare Information Assistant")
    st.divider()

    if is_authenticated():
        user = get_current_user()
        safe_name = html.escape(user["full_name"])
        safe_email = html.escape(user["email"])
        safe_role = html.escape(user["role"])

        st.markdown(
            f"""
            <div class="medi-user-box">
                <strong>👤 {safe_name}</strong><br>
                <span style="font-size: 0.85rem; color: #475569;">{safe_email}</span><br>
                <span class="medi-role-pill">Role: {safe_role}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav_pages = get_nav_pages()
        st.markdown("**Navigation**")
        if st.session_state.get("sidebar_nav") not in nav_pages:
            st.session_state["sidebar_nav"] = PAGE_DASHBOARD
            st.session_state["current_page"] = PAGE_DASHBOARD

        st.radio(
            "Select Page",
            options=nav_pages,
            key="sidebar_nav",
            label_visibility="collapsed",
            on_change=_sync_sidebar_nav,
        )

        if is_admin():
            st.caption("🛡️ Administrator access enabled")

        st.divider()
        if st.button("🚪 Logout", key="logout_btn", width="stretch"):
            logout_user()
            st.rerun()
    else:
        st.markdown("**Welcome**")
        st.info("Sign in or register on the main page to unlock your healthcare assistant.")
        st.caption(
            "Includes AI Chatbot, PDF Report Analyzer, Symptom Guide, Health Tips, "
            "Report & Chat History, and Profile Management."
        )

# 5. Show one-time session notices (such as safe logout message)
if st.session_state.get("auth_notice"):
    st.info(st.session_state["auth_notice"])
    st.session_state["auth_notice"] = None

# 6. Main Content Routing
if is_authenticated():
    active_page = st.session_state.get("current_page", PAGE_DASHBOARD)
    if active_page == PAGE_ADMIN and not is_admin():
        active_page = PAGE_DASHBOARD
        st.session_state["current_page"] = PAGE_DASHBOARD
        st.session_state["sidebar_nav"] = PAGE_DASHBOARD
    render_fn = PAGE_RENDERERS.get(active_page, render_dashboard_page)
    render_fn()
else:
    render_home_page()

st.divider()

# 7. Healthcare Safety Disclaimer & Footer
render_medical_disclaimer(
    "This application provides general health information, not medical diagnosis. "
    "Always consult a qualified healthcare professional for medical advice or treatment."
)
render_footer()
