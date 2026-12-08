"""Dedicated per-user AI Chat History page module."""

import streamlit as st

from database.chat_queries import (
    clear_user_chat_history,
    delete_chat_message,
    search_user_chat_history,
)
from utils.session import PAGE_CHATBOT, require_authentication, set_current_page
from utils.styles import render_hero_header


def _format_chat_transcript(messages: list[dict], user_name: str) -> str:
    """Format user chat messages into a clean downloadable Markdown transcript."""
    lines = [
        f"# MediAssist AI Chat Transcript — {user_name}",
        "",
    ]
    for msg in messages:
        speaker = "You" if msg["role"] == "user" else "MediAssist AI"
        timestamp = msg.get("created_at", "")
        lines.append(f"### {speaker} ({timestamp})")
        lines.append(msg["message"])
        lines.append("")
    return "\n".join(lines)


def render_chat_history_page() -> None:
    """Display, search, export, and clear the logged-in user's chat history."""
    user = require_authentication()

    render_hero_header(
        title="📜 Chat History",
        subtitle="Review your past AI Healthcare Chatbot conversations with timestamps.",
        badge_text="Private Conversation Archive",
    )

    f1, f2 = st.columns([2, 1])
    with f1:
        search_term = st.text_input(
            "Search Messages",
            placeholder="Search by keyword...",
            key="chat_history_search",
        )
    with f2:
        role_filter = st.selectbox(
            "Filter Speaker",
            options=["All", "user", "assistant"],
            key="chat_history_role_filter",
        )

    messages = search_user_chat_history(
        user_id=user["id"],
        search_term=search_term,
        role_filter=role_filter,
        limit=200,
    )

    if not messages:
        st.info("No saved chat messages found for your account matching these filters.")
        st.button(
            "💬 Open AI Healthcare Chatbot",
            key="chat_history_to_bot_btn",
            on_click=set_current_page,
            args=(PAGE_CHATBOT,),
        )
        return

    top_left, top_mid, top_right = st.columns([2, 1, 1])
    with top_left:
        st.caption(f"Showing {len(messages)} saved message(s)")
    with top_mid:
        st.download_button(
            "⬇️ Export Transcript",
            data=_format_chat_transcript(messages, user["full_name"]),
            file_name="mediassist_chat_history.md",
            mime="text/markdown",
            key="download_chat_transcript_btn",
            width="stretch",
        )
    with top_right:
        if st.button(
            "🗑️ Clear All History",
            key="chat_history_clear_all_btn",
            width="stretch",
        ):
            st.session_state["confirm_clear_chat_history"] = True

    if st.session_state.get("confirm_clear_chat_history"):
        st.warning(
            "Are you sure you want to permanently delete ALL of your saved chat messages? "
            "This action cannot be undone."
        )
        c1, c2, _ = st.columns([1, 1, 3])
        with c1:
            if st.button(
                "Yes, Delete All",
                key="confirm_clear_chat_history_yes",
                width="stretch",
            ):
                clear_user_chat_history(user["id"])
                st.session_state["confirm_clear_chat_history"] = False
                st.success("Your chat history has been cleared.")
                st.rerun()
        with c2:
            if st.button(
                "Cancel",
                key="confirm_clear_chat_history_no",
                width="stretch",
            ):
                st.session_state["confirm_clear_chat_history"] = False
                st.rerun()

    st.divider()
    for msg in messages:
        speaker_label = "You" if msg["role"] == "user" else "MediAssist AI"
        with st.chat_message(msg["role"]):
            msg_col, del_col = st.columns([10, 1])
            with msg_col:
                st.caption(f"**{speaker_label}** • 🕒 {msg.get('created_at', 'Unknown time')}")
                st.markdown(msg["message"])
            with del_col:
                if st.button(
                    "🗑️",
                    key=f"del_chat_msg_{msg['id']}",
                    help="Delete this message",
                ):
                    delete_chat_message(user["id"], msg["id"])
                    st.rerun()
