"""Editable User Profile page module for MediAssist AI."""

import streamlit as st

from database.auth_queries import update_user_profile
from database.dashboard_queries import calculate_profile_completion
from utils.session import refresh_session_user, require_authentication
from utils.styles import render_hero_header
from utils.validators import validate_profile_form

GENDER_OPTIONS = ["Prefer not to say", "Female", "Male", "Other"]
BLOOD_GROUP_OPTIONS = ["Unknown", "A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]


def render_profile_page() -> None:
    """Render the authenticated user's editable profile page."""
    user = require_authentication()

    render_hero_header(
        title="👤 My Healthcare Profile",
        subtitle="View and update your personal details stored securely in SQLite.",
        badge_text="Personal Information",
    )

    completion = calculate_profile_completion(user)
    st.progress(completion / 100, text=f"Profile Completion: {completion}%")

    # View Profile Summary Card
    with st.expander("👁️ View Current Profile Summary", expanded=True):
        v1, v2, v3 = st.columns(3)
        with v1:
            st.markdown(f"**Full Name:** {user.get('full_name') or 'Not set'}")
            st.markdown(f"**Email:** `{user.get('email') or 'Not set'}`")
        with v2:
            st.markdown(f"**Age:** {user.get('age') if user.get('age') else 'Not set'}")
            st.markdown(f"**Gender:** {user.get('gender') or 'Not set'}")
        with v3:
            st.markdown(f"**Blood Group:** {user.get('blood_group') or 'Not set'}")
            st.markdown(f"**Phone:** {user.get('phone') or 'Not set'}")

    current_gender = user.get("gender") or "Prefer not to say"
    if current_gender not in GENDER_OPTIONS:
        current_gender = "Prefer not to say"

    current_blood = user.get("blood_group") or "Unknown"
    if current_blood not in BLOOD_GROUP_OPTIONS:
        current_blood = "Unknown"

    current_age = int(user["age"]) if user.get("age") is not None else 0

    with st.form("edit_profile_form", clear_on_submit=False):
        st.subheader("Edit Profile Details")

        col1, col2 = st.columns(2)
        with col1:
            full_name = st.text_input(
                "Full Name",
                value=user.get("full_name", ""),
                key="profile_full_name",
            )
            email_display = st.text_input(
                "Email Address (Read-only)",
                value=user.get("email", ""),
                disabled=True,
                key="profile_email_readonly",
            )
            _ = email_display
            phone = st.text_input(
                "Phone Number",
                value=user.get("phone", ""),
                placeholder="e.g., +91 9876543210",
                key="profile_phone",
            )

        with col2:
            age_input = st.number_input(
                "Age (leave 0 if not specified)",
                min_value=0,
                max_value=120,
                value=current_age,
                step=1,
                key="profile_age",
            )
            gender = st.selectbox(
                "Gender",
                options=GENDER_OPTIONS,
                index=GENDER_OPTIONS.index(current_gender),
                key="profile_gender",
            )
            blood_group = st.selectbox(
                "Blood Group",
                options=BLOOD_GROUP_OPTIONS,
                index=BLOOD_GROUP_OPTIONS.index(current_blood),
                key="profile_blood_group",
            )

        emergency_contact = st.text_input(
            "Emergency Contact Number",
            value=user.get("emergency_contact", ""),
            placeholder="Optional phone number for emergency contact",
            key="profile_emergency_contact",
        )

        submitted = st.form_submit_button("💾 Save Profile Changes", width="stretch")

    if submitted:
        age_value = int(age_input) if age_input > 0 else None
        is_valid, error_msg = validate_profile_form(
            full_name=full_name,
            phone=phone,
            age=age_value,
            emergency_contact=emergency_contact,
        )
        if not is_valid:
            st.error(error_msg)
        else:
            success, updated_user, message = update_user_profile(
                user_id=user["id"],
                full_name=full_name,
                phone=phone,
                age=age_value,
                gender=gender,
                blood_group=blood_group,
                emergency_contact=emergency_contact,
            )
            if success and updated_user is not None:
                refresh_session_user(updated_user)
                st.success(message)
                st.rerun()
            else:
                st.error(message)
