"""AI Healthcare Chatbot module powered by Groq API and SQLite history."""

import streamlit as st

from database.chat_queries import (
    clear_user_chat_history,
    get_user_chat_history,
    save_chat_message,
)
from services.ai_config import GROQ_DEFAULT_MODEL
from services.groq_service import (
    generate_healthcare_chat_response,
    is_groq_configured,
)
from utils.session import require_authentication
from utils.styles import render_hero_header

STARTER_QUESTIONS = [
    "What does a Complete Blood Count (CBC) test generally check?",
    "What are healthy daily habits for better sleep and hydration?",
    "What questions should I ask my doctor before taking a new medicine?",
]


def _process_user_prompt(user_id: int, prompt_text: str, history: list[dict]) -> None:
    """Send user prompt to Groq AI with context, save real turns, or show error."""
    clean_prompt = prompt_text.strip()
    if not clean_prompt:
        return

    with st.chat_message("user"):
        st.markdown(clean_prompt)

    with st.chat_message("assistant"):
        with st.spinner("MediAssist AI is reviewing your question..."):
            result = generate_healthcare_chat_response(
                user_message=clean_prompt,
                history=history,
                model=GROQ_DEFAULT_MODEL,
            )

        if result["ok"]:
            st.markdown(result["reply"])
            save_chat_message(user_id, "user", clean_prompt)
            save_chat_message(user_id, "assistant", result["reply"])
            st.rerun()
        else:
            st.error(result["error"])


def render_chatbot_page() -> None:
    """Render the authenticated user's AI Healthcare Chatbot page."""
    user = require_authentication()

    render_hero_header(
        title="💬 AI Healthcare Chatbot",
        subtitle=(
            "Ask general health, wellness, symptom-education, and medical term "
            "questions powered by live Groq AI."
        ),
        badge_text="Live Groq AI • Educational Health Information",
    )

    st.warning(
        "🚨 **Emergency & Safety Notice:** MediAssist AI provides general health "
        "information only. It does **not** diagnose diseases or prescribe medicines. "
        "If you experience severe chest pain, difficulty breathing, sudden weakness, "
        "or another medical emergency, call your local emergency services "
        "(such as 911 / 112 / 108) or seek urgent medical care immediately."
    )

    api_ready = is_groq_configured()
    history = get_user_chat_history(user_id=user["id"], limit=50)

    status_col, model_col, action_col = st.columns([2, 2, 1])
    with status_col:
        if api_ready:
            st.success("🟢 Groq AI Connected")
        else:
            st.error("⚠️ GROQ_API_KEY missing in .env")
    with model_col:
        st.info(f"🤖 Model: `{GROQ_DEFAULT_MODEL}`")
    with action_col:
        if st.button(
            "🗑️ Clear Chat",
            key="clear_chat_btn",
            width="stretch",
            disabled=len(history) == 0,
        ):
            st.session_state["confirm_clear_chat"] = True

    if st.session_state.get("confirm_clear_chat") and history:
        st.warning("Are you sure you want to permanently clear your saved chat conversation?")
        c_yes, c_no, _ = st.columns([1, 1, 3])
        with c_yes:
            if st.button("Yes, Clear Chat", key="confirm_clear_chat_yes", width="stretch"):
                clear_user_chat_history(user["id"])
                st.session_state["confirm_clear_chat"] = False
                st.rerun()
        with c_no:
            if st.button("Cancel", key="confirm_clear_chat_no", width="stretch"):
                st.session_state["confirm_clear_chat"] = False
                st.rerun()

    if not api_ready:
        st.info(
            "To enable live AI replies, add `GROQ_API_KEY=...` inside "
            "the project root `.env` file and refresh the page."
        )

    # Starter questions when conversation is empty
    selected_starter = None
    if not history:
        st.markdown("**💡 Try a sample question to begin:**")
        s_cols = st.columns(len(STARTER_QUESTIONS))
        for idx, question in enumerate(STARTER_QUESTIONS):
            with s_cols[idx]:
                if st.button(
                    question,
                    key=f"starter_q_{idx}",
                    width="stretch",
                    disabled=not api_ready,
                ):
                    selected_starter = question

    # Render saved per-user conversation from SQLite with timestamps
    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["message"])
            if msg.get("created_at"):
                st.caption(f"🕒 {msg['created_at']}")

    # Handle either starter button click or chat_input submission
    typed_prompt = st.chat_input(
        "Ask a general health, wellness, or medical term question...",
        key="healthcare_chat_input",
    )

    active_prompt = selected_starter or typed_prompt
    if active_prompt:
        _process_user_prompt(
            user_id=user["id"],
            prompt_text=active_prompt,
            history=history,
        )
