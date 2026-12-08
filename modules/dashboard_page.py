"""Professional User Dashboard module for MediAssist AI."""

import html
import streamlit as st

from database.chat_queries import get_recent_user_chats
from database.dashboard_queries import get_user_dashboard_stats, get_user_reports
from utils.session import (
    PAGE_ANALYZER,
    PAGE_CHATBOT,
    PAGE_CHAT_HISTORY,
    PAGE_HISTORY,
    PAGE_PROFILE,
    PAGE_SETTINGS,
    PAGE_SYMPTOMS,
    PAGE_TIPS,
    require_authentication,
    set_current_page,
)
from utils.styles import (
    render_feature_card,
    render_hero_header,
    render_stat_card,
)


def render_dashboard_page() -> None:
    """Render the authenticated user's personalized dashboard with live SQLite data."""
    user = require_authentication()
    stats = get_user_dashboard_stats(user["id"], user)

    render_hero_header(
        title=f"👋 Welcome back, {user['full_name']}!",
        subtitle=(
            "Review your health information activity, open AI tools, and manage your "
            "private reports and conversations from one place."
        ),
        badge_text=f"Personal Healthcare Dashboard • Role: {user['role'].upper()}",
    )

    # 1. Dashboard Statistics Cards (from real SQLite data)
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        render_stat_card(
            icon="📄",
            label="Reports Analyzed",
            value=stats["reports_count"],
            caption="Saved to your private history",
        )
    with col2:
        render_stat_card(
            icon="💬",
            label="AI Chat Messages",
            value=stats["chats_count"],
            caption="Saved Groq AI messages",
        )
    with col3:
        render_stat_card(
            icon="💡",
            label="Health Tips Viewed",
            value=f"{stats['tips_viewed_count']} / {stats['tips_count']}",
            caption="Tracked from your wellness reading",
        )
    with col4:
        render_stat_card(
            icon="👤",
            label="Profile Completion",
            value=f"{stats['profile_completion']}%",
            caption="Update details in User Profile",
        )

    st.write("")
    st.subheader("🚀 Quick Actions")

    row1_c1, row1_c2, row1_c3 = st.columns(3)
    with row1_c1:
        render_feature_card(
            icon="💬",
            title="AI Healthcare Chatbot",
            description="Ask general wellness, symptom-education, and medical terminology questions.",
        )
        st.button(
            "Open AI Chatbot",
            key="dash_btn_chat",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_CHATBOT,),
        )
    with row1_c2:
        render_feature_card(
            icon="📄",
            title="Medical Report Analyzer",
            description="Upload a medical PDF for structured, plain-language AI explanations.",
        )
        st.button(
            "Open Report Analyzer",
            key="dash_btn_analyzer",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_ANALYZER,),
        )
    with row1_c3:
        render_feature_card(
            icon="💡",
            title="Health Tips",
            description="Explore nutrition, hydration, sleep, exercise, and preventive care tips.",
        )
        st.button(
            "Browse Health Tips",
            key="dash_btn_tips",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_TIPS,),
        )

    st.write("")
    row2_c1, row2_c2, row2_c3 = st.columns(3)
    with row2_c1:
        render_feature_card(
            icon="🗂️",
            title="Report History",
            description="View, download, or delete your previously analyzed medical reports.",
        )
        st.button(
            "Open Report History",
            key="dash_btn_history",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_HISTORY,),
        )
    with row2_c2:
        render_feature_card(
            icon="👤",
            title="User Profile",
            description="View or update your age, gender, blood group, and contact info.",
        )
        st.button(
            "Open User Profile",
            key="dash_btn_profile",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_PROFILE,),
        )
    with row2_c3:
        render_feature_card(
            icon="⚙️",
            title="Settings",
            description="Change your password, review privacy info, and manage saved history.",
        )
        st.button(
            "Open Settings",
            key="dash_btn_settings",
            width="stretch",
            on_click=set_current_page,
            args=(PAGE_SETTINGS,),
        )

    st.write("")
    st.button(
        "🩺 Open AI Symptom Information Assistant",
        key="dash_btn_symptoms",
        width="stretch",
        on_click=set_current_page,
        args=(PAGE_SYMPTOMS,),
    )

    st.write("")
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("🗂️ Recent Medical Reports")
        recent_reports = get_user_reports(user["id"])[:4]
        if not recent_reports:
            st.info(
                "No medical reports analyzed yet. Upload a PDF in the Medical Report "
                "Analyzer to view your recent reports here."
            )
        else:
            for item in recent_reports:
                safe_fname = html.escape(item["file_name"])
                safe_date = html.escape(item["created_at"])
                preview = item["ai_output"].replace("\n", " ").strip()[:110]
                if len(item["ai_output"].strip()) > 110:
                    preview += "..."
                safe_preview = html.escape(preview)
                st.markdown(
                    f"""
                    <div class="medi-info-box">
                        <h4>📄 {safe_fname}</h4>
                        <p><strong>Analyzed:</strong> {safe_date}<br>{safe_preview}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.button(
                "View All Reports",
                key="dash_view_all_reports",
                on_click=set_current_page,
                args=(PAGE_HISTORY,),
            )

    with right_col:
        st.subheader("💬 Recent Chat Activity")
        recent_chats = get_recent_user_chats(user["id"], limit=4)
        if not recent_chats:
            st.info(
                "No AI chat messages saved yet. Start a conversation in the AI Healthcare "
                "Chatbot to see your recent chat activity here."
            )
        else:
            for msg in recent_chats:
                role_label = "You" if msg["role"] == "user" else "MediAssist AI"
                role_icon = "🧑" if msg["role"] == "user" else "🤖"
                snippet = msg["message"].replace("\n", " ").strip()[:110]
                if len(msg["message"].strip()) > 110:
                    snippet += "..."
                st.markdown(
                    f"""
                    <div class="medi-info-box">
                        <h4>{role_icon} {role_label} • {html.escape(msg['created_at'])}</h4>
                        <p>{html.escape(snippet)}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            st.button(
                "View Full Chat History",
                key="dash_view_chat_history",
                on_click=set_current_page,
                args=(PAGE_CHAT_HISTORY,),
            )
