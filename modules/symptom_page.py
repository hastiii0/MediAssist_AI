"""AI Symptom Information Assistant page module."""

import streamlit as st

from database.dashboard_queries import record_user_activity
from services.ai_config import GROQ_DEFAULT_MODEL
from services.groq_service import is_groq_configured
from services.symptom_service import generate_symptom_information
from utils.session import require_authentication
from utils.styles import render_hero_header, render_medical_disclaimer
from utils.validators import validate_symptom_form

DURATION_OPTIONS = [
    "Less than 24 hours",
    "1 to 3 days",
    "4 to 7 days",
    "1 to 2 weeks",
    "More than 2 weeks",
    "Intermittent / recurring",
]

SEVERITY_OPTIONS = ["Mild", "Moderate", "Severe"]


def render_symptom_page() -> None:
    """Render the educational AI Symptom Information Assistant."""
    user = require_authentication()

    render_hero_header(
        title="🩺 AI Symptom Information Assistant",
        subtitle=(
            "Get plain-language educational information, general self-care guidance, "
            "warning signs, and questions to ask your doctor."
        ),
        badge_text="Educational Only • Non-Diagnostic Symptom Guide",
    )

    render_medical_disclaimer(
        "This tool provides general symptom education only. It NEVER provides a confirmed "
        "diagnosis, prescribes medicines, recommends dosages, or declares a symptom harmless. "
        "Always seek medical advice from a qualified healthcare professional."
    )
    st.write("")

    api_ready = is_groq_configured()
    if not api_ready:
        st.error("Groq AI is not configured. Add GROQ_API_KEY to the project root .env file.")

    with st.form("symptom_info_form", clear_on_submit=False):
        st.subheader("Describe the Symptom for Educational Information")
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            symptom_name = st.text_input(
                "Symptom Name",
                placeholder="e.g., Persistent headache, sore throat, mild fatigue",
                key="symptom_name_input",
            )
        with col2:
            duration = st.selectbox(
                "Duration",
                options=DURATION_OPTIONS,
                key="symptom_duration_select",
            )
        with col3:
            severity = st.selectbox(
                "Severity",
                options=SEVERITY_OPTIONS,
                key="symptom_severity_select",
            )

        additional_description = st.text_area(
            "Additional Description (optional)",
            placeholder="Share general context such as what makes it better or worse, or other accompanying symptoms...",
            height=110,
            key="symptom_description_input",
        )

        submitted = st.form_submit_button(
            "🔍 Get Educational Symptom Information",
            width="stretch",
            disabled=not api_ready,
        )

    if submitted:
        is_valid, err_msg = validate_symptom_form(
            symptom_name=symptom_name,
            duration=duration,
            severity=severity,
            additional_description=additional_description,
        )
        if not is_valid:
            st.error(err_msg)
        else:
            with st.spinner("Generating structured educational symptom information..."):
                result = generate_symptom_information(
                    symptom_name=symptom_name,
                    duration=duration,
                    severity=severity,
                    additional_description=additional_description,
                    model=GROQ_DEFAULT_MODEL,
                )

            if not result["ok"]:
                st.error(result["error"])
            else:
                record_user_activity(
                    user_id=user["id"],
                    activity_type="symptom_check",
                    details=f"{symptom_name.strip()[:80]} ({severity})",
                )
                st.session_state["symptom_analysis_result"] = {
                    "user_id": user["id"],
                    "symptom": symptom_name.strip(),
                    "duration": duration,
                    "severity": severity,
                    "content": result["content"],
                    "emergency_flags": result["emergency_flags"],
                }

    saved_result = st.session_state.get("symptom_analysis_result")
    if saved_result and saved_result.get("user_id") == user["id"]:
        st.divider()
        if saved_result["emergency_flags"]:
            flags_text = ", ".join(saved_result["emergency_flags"])
            st.error(
                f"🚨 **URGENT MEDICAL ATTENTION ADVISED:** Your description mentions "
                f"potential emergency warning signs ({flags_text}). Please call your local "
                "emergency number (such as 911 / 112 / 108) or seek urgent medical care immediately."
            )
        elif saved_result["severity"] == "Severe":
            st.warning(
                "⚠️ **Severity Notice:** Because you rated this symptom as **Severe**, "
                "please consider prompt evaluation by a doctor or urgent care clinic."
            )

        st.subheader(
            f"Educational Guide: {saved_result['symptom']} "
            f"({saved_result['severity']} • {saved_result['duration']})"
        )
        st.markdown(saved_result["content"])

        st.download_button(
            "⬇️ Download Educational Notes",
            data=(
                f"# Symptom Information: {saved_result['symptom']}\n"
                f"Duration: {saved_result['duration']} | Severity: {saved_result['severity']}\n\n"
                f"{saved_result['content']}\n"
            ),
            file_name="symptom_educational_notes.md",
            mime="text/markdown",
            key="download_symptom_notes_btn",
        )
