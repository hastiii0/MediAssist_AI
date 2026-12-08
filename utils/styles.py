"""Reusable healthcare-themed UI styles and components for MediAssist AI.

Color Palette:
- Deep Healthcare Blue : #0369A1 / #0284C7
- Light Cyan Accent    : #E0F7FA / #ECFEFF / #BAE6FD
- Clean White Surface  : #FFFFFF / #F8FCFF
- Slate Navy Text      : #0F172A / #475569
"""

import html
import streamlit as st


def load_custom_css() -> None:
    """Inject global blue, white, and light-cyan CSS styling into the Streamlit app."""
    st.markdown(
        """
        <style>
        /* Main page background with subtle top cyan-blue glow */
        .stApp {
            background: linear-gradient(180deg, #F0F9FF 0%, #FFFFFF 35%, #F8FCFF 100%);
            color: #0F172A;
        }

        /* Tighten top padding for a crisp dashboard layout */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2.5rem;
            max-width: 1200px;
        }

        /* Sidebar styling in soft blue-white gradient */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #E0F2FE 0%, #F0FDFA 100%);
            border-right: 1px solid #BAE6FD;
        }

        /* Primary buttons */
        div.stButton > button {
            background: linear-gradient(90deg, #0284C7 0%, #0891B2 100%);
            color: #FFFFFF;
            border: none;
            border-radius: 10px;
            padding: 0.55rem 1.4rem;
            font-weight: 600;
            letter-spacing: 0.2px;
            box-shadow: 0 4px 12px rgba(2, 132, 199, 0.20);
            transition: all 0.2s ease-in-out;
        }

        div.stButton > button:hover {
            background: linear-gradient(90deg, #0369A1 0%, #0E7490 100%);
            color: #FFFFFF;
            box-shadow: 0 6px 16px rgba(3, 105, 161, 0.28);
            transform: translateY(-1px);
        }

        /* Clean white rounded inputs with light-blue border */
        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea {
            background-color: #FFFFFF;
            border: 1.5px solid #BAE6FD;
            border-radius: 10px;
            padding: 0.6rem 0.85rem;
            color: #0F172A;
        }

        div[data-testid="stTextInput"] input:focus,
        div[data-testid="stTextArea"] textarea:focus {
            border-color: #0284C7;
            box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.15);
        }

        /* Clean white form container */
        div[data-testid="stForm"] {
            background-color: #FFFFFF;
            border: 1px solid #BAE6FD;
            border-radius: 14px;
            padding: 1.25rem 1.35rem;
            box-shadow: 0 6px 18px rgba(14, 116, 144, 0.06);
        }

        /* Form submit buttons matching primary healthcare theme */
        div[data-testid="stFormSubmitButton"] > button {
            background: linear-gradient(90deg, #0284C7 0%, #0891B2 100%);
            color: #FFFFFF;
            border: none;
            border-radius: 10px;
            padding: 0.55rem 1.4rem;
            font-weight: 600;
            box-shadow: 0 4px 12px rgba(2, 132, 199, 0.20);
        }

        div[data-testid="stFormSubmitButton"] > button:hover {
            background: linear-gradient(90deg, #0369A1 0%, #0E7490 100%);
            color: #FFFFFF;
        }

        /* User profile badge in sidebar */
        .medi-user-box {
            background-color: #FFFFFF;
            border: 1px solid #BAE6FD;
            border-left: 4px solid #0284C7;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.75rem;
        }

        .medi-role-pill {
            display: inline-block;
            background-color: #E0F7FA;
            color: #0369A1;
            border: 1px solid #A5F3FC;
            border-radius: 999px;
            padding: 0.15rem 0.65rem;
            font-size: 0.75rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-top: 0.35rem;
        }

        /* Dashboard Statistics KPI Cards */
        .medi-stat-card {
            background: linear-gradient(180deg, #FFFFFF 0%, #F0F9FF 100%);
            border: 1px solid #BAE6FD;
            border-left: 5px solid #0284C7;
            border-radius: 14px;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 6px 16px rgba(2, 132, 199, 0.07);
            margin-bottom: 0.75rem;
        }

        .medi-stat-top {
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0.4rem;
        }

        .medi-stat-label {
            font-size: 0.85rem;
            font-weight: 600;
            color: #475569;
        }

        .medi-stat-icon {
            font-size: 1.25rem;
            background-color: #E0F7FA;
            padding: 0.25rem 0.5rem;
            border-radius: 8px;
        }

        .medi-stat-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: #0369A1;
            line-height: 1.15;
        }

        .medi-stat-caption {
            font-size: 0.8rem;
            color: #64748B;
            margin-top: 0.3rem;
        }

        /* Health Tip Cards */
        .medi-tip-card {
            background-color: #FFFFFF;
            border: 1px solid #BAE6FD;
            border-top: 4px solid #0891B2;
            border-radius: 14px;
            padding: 1.15rem 1.3rem;
            box-shadow: 0 6px 18px rgba(14, 116, 144, 0.06);
            margin-bottom: 0.9rem;
            height: 100%;
        }

        .medi-tip-badge {
            display: inline-block;
            background-color: #ECFEFF;
            color: #0E7490;
            border: 1px solid #A5F3FC;
            border-radius: 999px;
            padding: 0.15rem 0.65rem;
            font-size: 0.75rem;
            font-weight: 700;
            margin-bottom: 0.55rem;
        }

        .medi-tip-card h4 {
            margin: 0 0 0.45rem 0;
            color: #0369A1;
            font-size: 1.02rem;
            font-weight: 700;
        }

        .medi-tip-card p {
            margin: 0;
            color: #475569;
            font-size: 0.92rem;
            line-height: 1.5;
        }

        /* Upcoming Module Placeholder Box */
        .medi-placeholder {
            background: linear-gradient(135deg, #F0F9FF 0%, #ECFEFF 100%);
            border: 1.5px dashed #38BDF8;
            border-radius: 16px;
            padding: 1.5rem 1.75rem;
            margin: 0.75rem 0 1.25rem 0;
        }

        .medi-placeholder h3 {
            margin: 0 0 0.45rem 0;
            color: #0369A1;
            font-size: 1.2rem;
        }

        .medi-placeholder p {
            margin: 0;
            color: #334155;
            font-size: 0.95rem;
            line-height: 1.55;
        }

        /* Hero Banner */
        .medi-hero {
            background: linear-gradient(135deg, #0369A1 0%, #0284C7 55%, #06B6D4 100%);
            border-radius: 18px;
            padding: 2rem 2.25rem;
            color: #FFFFFF;
            box-shadow: 0 12px 30px rgba(2, 132, 199, 0.18);
            margin-bottom: 1.5rem;
        }

        .medi-badge {
            display: inline-block;
            background-color: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.35);
            color: #ECFEFF;
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            margin-bottom: 0.75rem;
        }

        .medi-hero h1 {
            margin: 0;
            font-size: 2.15rem;
            font-weight: 700;
            color: #FFFFFF;
        }

        .medi-hero p {
            margin: 0.55rem 0 0 0;
            font-size: 1.05rem;
            color: #E0F2FE;
            line-height: 1.5;
        }

        /* Healthcare White Cards with Light Cyan Accent */
        .medi-card {
            background-color: #FFFFFF;
            border: 1px solid #BAE6FD;
            border-top: 4px solid #06B6D4;
            border-radius: 14px;
            padding: 1.25rem 1.35rem;
            box-shadow: 0 6px 18px rgba(14, 116, 144, 0.06);
            height: 100%;
            margin-bottom: 0.75rem;
        }

        .medi-card-icon {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 42px;
            height: 42px;
            border-radius: 10px;
            background-color: #E0F7FA;
            color: #0369A1;
            font-size: 1.3rem;
            margin-bottom: 0.75rem;
        }

        .medi-card h3 {
            margin: 0 0 0.4rem 0;
            font-size: 1.05rem;
            font-weight: 700;
            color: #0369A1;
        }

        .medi-card p {
            margin: 0;
            font-size: 0.92rem;
            color: #475569;
            line-height: 1.5;
        }

        /* Welcome Section Panel */
        .medi-panel {
            background: linear-gradient(180deg, #FFFFFF 0%, #F0FDFA 100%);
            border: 1px solid #BAE6FD;
            border-radius: 16px;
            padding: 1.4rem 1.6rem;
            box-shadow: 0 6px 20px rgba(2, 132, 199, 0.07);
            margin-bottom: 1rem;
        }

        .medi-panel-title {
            color: #0369A1;
            font-size: 1.15rem;
            font-weight: 700;
            margin-bottom: 0.3rem;
        }

        .medi-panel-sub {
            color: #475569;
            font-size: 0.94rem;
            margin-bottom: 0;
        }

        /* Medical Disclaimer Box */
        .medi-disclaimer {
            background-color: #ECFEFF;
            border: 1px solid #A5F3FC;
            border-left: 5px solid #0284C7;
            border-radius: 12px;
            padding: 1rem 1.25rem;
            color: #0F172A;
            font-size: 0.92rem;
            line-height: 1.5;
            margin-top: 1rem;
        }

        .medi-disclaimer strong {
            color: #0369A1;
        }

        /* Footer */
        .medi-footer {
            text-align: center;
            color: #64748B;
            font-size: 0.85rem;
            margin-top: 2rem;
            padding-top: 1rem;
            border-top: 1px solid #E0F2FE;
        }

        /* Privacy & Info Callout Grid Cards */
        .medi-info-box {
            background-color: #FFFFFF;
            border: 1px solid #BAE6FD;
            border-left: 4px solid #0891B2;
            border-radius: 12px;
            padding: 1rem 1.2rem;
            box-shadow: 0 4px 14px rgba(2, 132, 199, 0.05);
            margin-bottom: 0.75rem;
        }

        .medi-info-box h4 {
            margin: 0 0 0.35rem 0;
            color: #0369A1;
            font-size: 0.98rem;
            font-weight: 700;
        }

        .medi-info-box p {
            margin: 0;
            color: #475569;
            font-size: 0.89rem;
            line-height: 1.5;
        }

        /* Status Pills */
        .medi-status-ok {
            display: inline-block;
            background-color: #DCFCE7;
            color: #166534;
            border: 1px solid #86EFAC;
            border-radius: 999px;
            padding: 0.15rem 0.65rem;
            font-size: 0.75rem;
            font-weight: 700;
        }

        .medi-status-warn {
            display: inline-block;
            background-color: #FEF3C7;
            color: #92400E;
            border: 1px solid #FDE68A;
            border-radius: 999px;
            padding: 0.15rem 0.65rem;
            font-size: 0.75rem;
            font-weight: 700;
        }

        /* Chat History Entry */
        .medi-chat-meta {
            font-size: 0.78rem;
            color: #64748B;
            margin-bottom: 0.25rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero_header(
    title: str,
    subtitle: str,
    badge_text: str = "AI-Powered Healthcare Information Assistant",
) -> None:
    """Render the blue-to-cyan gradient header banner at the top of a page."""
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    safe_badge = html.escape(badge_text)

    st.markdown(
        f"""
        <div class="medi-hero">
            <div class="medi-badge">{safe_badge}</div>
            <h1>{safe_title}</h1>
            <p>{safe_subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_feature_card(icon: str, title: str, description: str) -> None:
    """Render a clean white healthcare card with a light-cyan top accent."""
    safe_icon = html.escape(icon)
    safe_title = html.escape(title)
    safe_desc = html.escape(description)

    st.markdown(
        f"""
        <div class="medi-card">
            <div class="medi-card-icon">{safe_icon}</div>
            <h3>{safe_title}</h3>
            <p>{safe_desc}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_medical_disclaimer(
    message: str = (
        "This application provides general health information for educational purposes only. "
        "It does not diagnose diseases, replace a qualified doctor, or prescribe medicines."
    ),
) -> None:
    """Render a prominent healthcare safety disclaimer banner."""
    safe_msg = html.escape(message)
    st.markdown(
        f"""
        <div class="medi-disclaimer">
            <strong>🩺 Medical Information Notice:</strong> {safe_msg}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    """Render a subtle application footer."""
    st.markdown(
        """
        <div class="medi-footer">
            <strong>MediAssist AI</strong> • Educational Healthcare Information Platform •
            Built with Python, Streamlit, SQLite &amp; Groq AI •
            <em>Not a substitute for professional medical advice</em>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_info_box(title: str, body: str) -> None:
    """Render a compact white-and-cyan informational card."""
    safe_title = html.escape(title)
    safe_body = html.escape(body)
    st.markdown(
        f"""
        <div class="medi-info-box">
            <h4>{safe_title}</h4>
            <p>{safe_body}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(icon: str, label: str, value: str | int, caption: str) -> None:
    """Render a blue-and-white dashboard metric card."""
    safe_icon = html.escape(str(icon))
    safe_label = html.escape(str(label))
    safe_value = html.escape(str(value))
    safe_caption = html.escape(str(caption))

    st.markdown(
        f"""
        <div class="medi-stat-card">
            <div class="medi-stat-top">
                <span class="medi-stat-label">{safe_label}</span>
                <span class="medi-stat-icon">{safe_icon}</span>
            </div>
            <div class="medi-stat-value">{safe_value}</div>
            <div class="medi-stat-caption">{safe_caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_tip_card(category: str, title: str, content: str) -> None:
    """Render a healthcare wellness tip card with a cyan category badge."""
    safe_cat = html.escape(category)
    safe_title = html.escape(title)
    safe_content = html.escape(content)

    st.markdown(
        f"""
        <div class="medi-tip-card">
            <span class="medi-tip-badge">{safe_cat}</span>
            <h4>{safe_title}</h4>
            <p>{safe_content}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_phase_placeholder(
    icon: str,
    title: str,
    upcoming_phase: str,
    description: str,
    planned_items: list[str],
) -> None:
    """Render an honest placeholder box for AI modules scheduled in later phases."""
    safe_icon = html.escape(icon)
    safe_title = html.escape(title)
    safe_phase = html.escape(upcoming_phase)
    safe_desc = html.escape(description)

    st.markdown(
        f"""
        <div class="medi-placeholder">
            <div class="medi-tip-badge">{safe_phase}</div>
            <h3>{safe_icon} {safe_title}</h3>
            <p>{safe_desc}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if planned_items:
        st.markdown("**Planned Capabilities:**")
        for item in planned_items:
            st.markdown(f"- {item}")
