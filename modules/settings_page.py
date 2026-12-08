"""Account Settings page module (password, privacy, history management, and logout)."""

import streamlit as st

from database.auth_queries import authenticate_user, change_user_password
from database.chat_queries import clear_user_chat_history
from database.dashboard_queries import get_user_dashboard_stats
from database.report_queries import delete_all_user_reports
from utils.session import is_admin, logout_user, require_authentication
from utils.styles import render_hero_header, render_info_box
from utils.validators import validate_password_change_form


def render_settings_page() -> None:
    """Render account security settings, privacy info, and history management."""
    user = require_authentication()
    stats = get_user_dashboard_stats(user["id"], user)

    render_hero_header(
        title="⚙️ Account Settings",
        subtitle=(
            "Manage your password, review privacy protections, control saved history, "
            "and manage your active session."
        ),
        badge_text="Security, Privacy & Data Controls",
    )

    col_left, col_right = st.columns([3, 2])

    with col_left:
        with st.form("change_password_form", clear_on_submit=True):
            st.subheader("🔑 Change Password")
            current_pw = st.text_input(
                "Current Password",
                type="password",
                placeholder="Enter your current password",
                key="settings_current_pw",
            )
            new_pw = st.text_input(
                "New Password",
                type="password",
                placeholder="At least 8 characters with a letter and a number",
                key="settings_new_pw",
            )
            confirm_pw = st.text_input(
                "Confirm New Password",
                type="password",
                placeholder="Re-enter your new password",
                key="settings_confirm_pw",
            )
            submitted = st.form_submit_button("Update Password", width="stretch")

        if submitted:
            is_valid, error_msg = validate_password_change_form(
                current_pw, new_pw, confirm_pw
            )
            if not is_valid:
                st.error(error_msg)
            else:
                ok, message = change_user_password(
                    user_id=user["id"],
                    current_password=current_pw,
                    new_password=new_pw,
                )
                if ok:
                    st.success(message)
                else:
                    st.error(message)

    with col_right:
        st.subheader("🛡️ Account & Security Info")
        st.markdown(
            f"""
            - **Full Name:** {user['full_name']}
            - **Account Email:** `{user['email']}`
            - **Assigned Role:** `{user['role']}`
            - **Account Status:** `{'Active' if user['is_active'] else 'Inactive'}`
            - **Admin Access:** `{'Authorized Administrator' if is_admin() else 'Standard User'}`
            - **Member Since:** `{user['created_at']}`
            - **Password Storage:** `bcrypt` salted hash
            """
        )
        st.divider()
        if st.button("🚪 Logout of This Session", key="settings_logout_btn", width="stretch"):
            logout_user()
            st.rerun()

    st.divider()
    st.subheader("🔒 Privacy & Data Protection")
    p1, p2 = st.columns(2)
    with p1:
        render_info_box(
            "User-Isolated Storage",
            "Your medical reports, chat messages, and profile details are stored in SQLite and scoped strictly to your user ID.",
        )
    with p2:
        render_info_box(
            "AI Processing & PDFs",
            "Uploaded PDFs are processed in memory and never stored as files on disk. Report text is only sent to Groq AI with your consent.",
        )

    st.divider()
    st.subheader("🗂️ Chat & Report History Management")
    m1, m2 = st.columns(2)

    with m1:
        with st.form("settings_clear_chat_form", clear_on_submit=True):
            st.markdown(f"**💬 Saved Chat Messages:** `{stats['chats_count']}`")
            chat_confirm = st.checkbox(
                "I confirm I want to permanently delete all my saved chat messages.",
                key="settings_confirm_clear_chat_cb",
            )
            chat_pw = st.text_input(
                "Verify Current Password",
                type="password",
                placeholder="Enter current password to confirm",
                key="settings_clear_chat_pw",
            )
            clear_chat_submit = st.form_submit_button(
                "🗑️ Clear All Chat History",
                width="stretch",
                disabled=stats["chats_count"] == 0,
            )

        if clear_chat_submit:
            if not chat_confirm:
                st.error("Please check the confirmation box before clearing chat history.")
            elif not chat_pw:
                st.error("Please enter your current password to verify this action.")
            else:
                ok_auth, _, _ = authenticate_user(user["email"], chat_pw)
                if not ok_auth:
                    st.error("Password verification failed. Chat history was not deleted.")
                else:
                    deleted_count = clear_user_chat_history(user["id"])
                    st.success(f"Deleted {deleted_count} saved chat message(s).")
                    st.rerun()

    with m2:
        with st.form("settings_clear_reports_form", clear_on_submit=True):
            st.markdown(f"**📄 Saved Medical Reports:** `{stats['reports_count']}`")
            report_confirm = st.checkbox(
                "I confirm I want to permanently delete all my saved report summaries.",
                key="settings_confirm_clear_reports_cb",
            )
            report_pw = st.text_input(
                "Verify Current Password",
                type="password",
                placeholder="Enter current password to confirm",
                key="settings_clear_reports_pw",
            )
            clear_reports_submit = st.form_submit_button(
                "🗑️ Clear All Report History",
                width="stretch",
                disabled=stats["reports_count"] == 0,
            )

        if clear_reports_submit:
            if not report_confirm:
                st.error("Please check the confirmation box before deleting report history.")
            elif not report_pw:
                st.error("Please enter your current password to verify this action.")
            else:
                ok_auth, _, _ = authenticate_user(user["email"], report_pw)
                if not ok_auth:
                    st.error("Password verification failed. Report history was not deleted.")
                else:
                    deleted_count = delete_all_user_reports(user["id"])
                    st.success(f"Deleted {deleted_count} saved medical report(s).")
                    st.rerun()
