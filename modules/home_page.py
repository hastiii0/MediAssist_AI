"""Public landing / Home Page module for unauthenticated visitors."""

import streamlit as st

from modules.auth_page import render_auth_page
from utils.styles import (
    render_feature_card,
    render_hero_header,
    render_info_box,
)


def render_home_page() -> None:
    """Render the MediAssist AI landing page with branding, features, privacy, and auth."""
    render_hero_header(
        title="🏥 MediAssist AI",
        subtitle=(
            "Welcome to MediAssist AI — your clear, private, AI-powered healthcare "
            "information, medical report explanation, and daily wellness assistant."
        ),
        badge_text="AI-Powered Healthcare Information Assistant",
    )

    st.markdown(
        """
        <div class="medi-panel">
            <div class="medi-panel-title">🩺 What is MediAssist AI?</div>
            <p class="medi-panel-sub">
                MediAssist AI helps individuals understand everyday health concepts, medical
                terminology, and lab report summaries in plain, easy-to-read language.
                Sign in or create a free account below to access your personal healthcare workspace.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("✨ Key Features")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_feature_card(
            icon="💬",
            title="AI Healthcare Chatbot",
            description=(
                "Ask general health, wellness, medical terminology, and medicine education "
                "questions in plain language with saved conversation history."
            ),
        )
    with col2:
        render_feature_card(
            icon="📄",
            title="Medical Report Analyzer",
            description=(
                "Upload text-based medical PDFs to extract key lab parameters, compare stated "
                "reference ranges, and get structured educational summaries."
            ),
        )
    with col3:
        render_feature_card(
            icon="🩺",
            title="Symptom Info Assistant",
            description=(
                "Explore non-diagnostic symptom education, general self-care tips, red-flag "
                "warning signs, and helpful questions for your doctor."
            ),
        )
    with col4:
        render_feature_card(
            icon="💡",
            title="Daily Health Tips",
            description=(
                "Browse evidence-informed wellness tips across nutrition, hydration, sleep, "
                "exercise, mental wellness, hygiene, and preventive care."
            ),
        )

    st.write("")
    render_auth_page()

    st.write("")
    st.subheader("🔒 Privacy & Security")
    p1, p2, p3 = st.columns(3)
    with p1:
        render_info_box(
            "🔑 Salted Password Hashing",
            "User passwords are never stored in plain text. Every account is protected with bcrypt salted hashing.",
        )
    with p2:
        render_info_box(
            "🗂️ Private User-Scoped Data",
            "Your medical reports, chat conversations, and profile details are strictly isolated to your authenticated account.",
        )
    with p3:
        render_info_box(
            "📄 Consent & In-Memory PDFs",
            "Uploaded PDFs are processed in memory and never saved to disk. AI analysis only runs after your explicit consent.",
        )
