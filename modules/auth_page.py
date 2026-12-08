"""User Login and Registration UI module for MediAssist AI."""

import streamlit as st

from database.auth_queries import authenticate_user, create_user
from utils.session import login_user
from utils.validators import validate_login_form, validate_registration_form


def render_auth_page() -> None:
    """Render the Login and Registration tabs with validation and SQLite storage."""
    st.markdown(
        """
        <div class="medi-panel">
            <div class="medi-panel-title">🔐 Account Access</div>
            <p class="medi-panel-sub">
                Sign in to your MediAssist AI account or register as a new user.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    login_tab, register_tab = st.tabs(["🔑 Login", "📝 Register"])

    with login_tab:
        with st.form("login_form", clear_on_submit=False):
            st.subheader("Sign In")
            email = st.text_input(
                "Email Address",
                placeholder="you@example.com",
                key="login_email",
            )
            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter your password",
                key="login_password",
            )
            submitted = st.form_submit_button("Login to MediAssist AI", width="stretch")

        if submitted:
            is_valid, error_msg = validate_login_form(email, password)
            if not is_valid:
                st.error(error_msg)
            else:
                success, user_data, message = authenticate_user(email, password)
                if success and user_data is not None:
                    login_user(user_data)
                    st.rerun()
                else:
                    st.error(message)

    with register_tab:
        with st.form("register_form", clear_on_submit=False):
            st.subheader("Create a New Account")
            full_name = st.text_input(
                "Full Name",
                placeholder="e.g., Aarav Sharma",
                key="reg_full_name",
            )
            reg_email = st.text_input(
                "Email Address",
                placeholder="you@example.com",
                key="reg_email",
            )
            reg_password = st.text_input(
                "Password",
                type="password",
                placeholder="At least 8 characters with a letter and a number",
                help="Must be 8-72 bytes and include at least 1 letter and 1 digit.",
                key="reg_password",
            )
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Re-enter your password",
                key="reg_confirm_password",
            )
            reg_submitted = st.form_submit_button("Create Account", width="stretch")

        if reg_submitted:
            is_valid, error_msg = validate_registration_form(
                full_name=full_name,
                email=reg_email,
                password=reg_password,
                confirm_password=confirm_password,
            )
            if not is_valid:
                st.error(error_msg)
            else:
                success, message = create_user(
                    full_name=full_name,
                    email=reg_email,
                    password=reg_password,
                    role="user",
                )
                if success:
                    st.success(message)
                    st.info("Switch to the **🔑 Login** tab above to sign in.")
                else:
                    st.error(message)
