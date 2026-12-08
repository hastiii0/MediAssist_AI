"""Role-restricted Admin Dashboard module for MediAssist AI."""

import sys
import pandas as pd
import pypdf
import streamlit as st

from database.admin_queries import (
    get_admin_system_stats,
    get_all_users_summary,
    set_user_active_status,
    set_user_role_by_admin,
)
from services.ai_config import GROQ_DEFAULT_MODEL
from services.groq_service import is_groq_configured
from utils.session import require_admin
from utils.styles import render_hero_header, render_stat_card


def render_admin_page() -> None:
    """Render the Admin Dashboard (strictly restricted to active admin accounts)."""
    admin_user = require_admin()

    render_hero_header(
        title="🛡️ Admin Dashboard",
        subtitle=(
            "Monitor aggregate platform statistics, manage user account status, and "
            "verify system configuration without exposing private medical content."
        ),
        badge_text="Role-Based Administrator Console",
    )

    stats = get_admin_system_stats(admin_user["id"])
    users_summary = get_all_users_summary(admin_user["id"])
    if stats is None or users_summary is None:
        st.error("🚫 Unable to load admin statistics. Active admin authorization is required.")
        return

    # 1. Aggregate Application Statistics (no private report or chat contents exposed)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_stat_card(
            icon="👥",
            label="Registered Users",
            value=stats["total_users"],
            caption=f"{stats['active_users']} active • {stats['inactive_users']} inactive",
        )
    with c2:
        render_stat_card(
            icon="📄",
            label="Reports Analyzed",
            value=stats["total_reports"],
            caption="Aggregate platform count",
        )
    with c3:
        render_stat_card(
            icon="💬",
            label="Total Chat Messages",
            value=stats["total_chats"],
            caption="Aggregate AI chat turns",
        )
    with c4:
        render_stat_card(
            icon="💡",
            label="Health Tips & Activity",
            value=stats["total_tips"],
            caption=f"{stats['total_activities']} tracked user actions",
        )

    st.write("")
    st.subheader("👥 User Account Management")
    st.caption(
        "Privacy protection: user metadata and aggregate counts are shown below. "
        "Private medical report text and AI chat contents are never displayed."
    )

    if users_summary:
        table_df = pd.DataFrame(
            [
                {
                    "ID": u["id"],
                    "Full Name": u["full_name"],
                    "Email": u["email"],
                    "Role": u["role"],
                    "Status": "Active" if u["is_active"] else "Inactive",
                    "Reports": u["report_count"],
                    "Chat Messages": u["chat_count"],
                    "Joined": u["created_at"],
                }
                for u in users_summary
            ]
        )
        st.dataframe(table_df, hide_index=True, width="stretch")

        manage_col1, manage_col2 = st.columns(2)

        user_options = {
            f"#{u['id']} — {u['full_name']} ({u['email']}) [{u['role']}, {'Active' if u['is_active'] else 'Inactive'}]": u
            for u in users_summary
        }

        with manage_col1:
            with st.form("admin_toggle_status_form"):
                st.markdown("**Activate / Deactivate User Account**")
                selected_label = st.selectbox(
                    "Select User Account",
                    options=list(user_options.keys()),
                    key="admin_status_target_user",
                )
                target_user = user_options[selected_label]
                desired_state = st.radio(
                    "Target Account Status",
                    options=["Active", "Inactive"],
                    index=0 if target_user["is_active"] else 1,
                    horizontal=True,
                    key="admin_desired_status",
                )
                status_submit = st.form_submit_button("Apply Account Status", width="stretch")

            if status_submit:
                ok, msg = set_user_active_status(
                    admin_user_id=admin_user["id"],
                    target_user_id=target_user["id"],
                    is_active=(desired_state == "Active"),
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

        with manage_col2:
            with st.form("admin_role_form"):
                st.markdown("**Manage User Role**")
                selected_role_label = st.selectbox(
                    "Select User Account",
                    options=list(user_options.keys()),
                    key="admin_role_target_user",
                )
                role_target = user_options[selected_role_label]
                desired_role = st.selectbox(
                    "Role",
                    options=["user", "admin"],
                    index=0 if role_target["role"] == "user" else 1,
                    key="admin_desired_role",
                )
                role_submit = st.form_submit_button("Update User Role", width="stretch")

            if role_submit:
                ok, msg = set_user_role_by_admin(
                    admin_user_id=admin_user["id"],
                    target_user_id=role_target["id"],
                    new_role=desired_role,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    st.divider()
    st.subheader("🩺 System Health & Configuration Status")
    groq_ok = is_groq_configured()
    h1, h2 = st.columns(2)
    with h1:
        st.markdown(
            f"""
            - **SQLite Database:** Connected (`{stats['db_size_kb']} KB`)
            - **Admin Accounts:** `{stats['admin_users']}`
            - **Groq API Key Status:** `{'Configured in .env' if groq_ok else 'Missing / Not Configured'}`
            - **Default Groq Model:** `{GROQ_DEFAULT_MODEL}`
            """
        )
    with h2:
        st.markdown(
            f"""
            - **Python Version:** `{sys.version.split()[0]}`
            - **Streamlit Version:** `{st.__version__}`
            - **Pandas Version:** `{pd.__version__}`
            - **PyPDF Version:** `{pypdf.__version__}`
            """
        )
