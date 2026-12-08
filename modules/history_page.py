"""User-specific Medical Report History page module with delete confirmation."""

import streamlit as st

from database.dashboard_queries import get_user_reports
from database.report_queries import delete_user_report
from utils.session import PAGE_ANALYZER, require_authentication, set_current_page
from utils.styles import render_hero_header


def render_history_page() -> None:
    """Display medical reports belonging strictly to the logged-in user."""
    user = require_authentication()

    render_hero_header(
        title="🗂️ Medical Report History",
        subtitle="Review, download, or manage your previously analyzed medical reports.",
        badge_text="Private User Records",
    )

    f_col1, f_col2 = st.columns([1, 2])
    with f_col1:
        filter_type = st.selectbox(
            "Filter by Report Type",
            options=["All", "pdf_analysis", "summary"],
            key="history_type_filter",
        )
    with f_col2:
        search_query = st.text_input(
            "Search Reports",
            placeholder="Search by filename or summary keyword...",
            key="history_search_input",
        )

    reports = get_user_reports(
        user_id=user["id"],
        report_type=filter_type,
        search_query=search_query,
    )

    if not reports:
        st.info(
            "No saved reports found for your account matching your criteria. "
            "Reports you analyze will appear here privately for your account only."
        )
        st.button(
            "📄 Go to Medical Report Analyzer",
            key="history_to_analyzer_btn",
            on_click=set_current_page,
            args=(PAGE_ANALYZER,),
        )
        return

    st.caption(f"Showing {len(reports)} saved report(s)")

    for report in reports:
        preview = report["ai_output"].replace("\n", " ").strip()[:140]
        if len(report["ai_output"].strip()) > 140:
            preview += "..."

        with st.expander(
            f"📄 {report['file_name']} • {report['created_at']} • {preview[:60]}"
        ):
            st.caption(
                f"**File:** {report['file_name']} | "
                f"**Type:** {report['report_type']} | "
                f"**Analyzed:** {report['created_at']}"
            )
            st.markdown(report["ai_output"])

            if report.get("extracted_text"):
                with st.expander("View Extracted Report Text", expanded=False):
                    st.text(report["extracted_text"])

            act1, act2 = st.columns([1, 1])
            with act1:
                st.download_button(
                    "⬇️ Download Summary",
                    data=report["ai_output"],
                    file_name=f"{report['file_name'].rsplit('.', 1)[0]}_summary.md",
                    mime="text/markdown",
                    key=f"download_history_report_{report['id']}",
                    width="stretch",
                )
            with act2:
                if st.button(
                    "🗑️ Delete Report",
                    key=f"delete_report_btn_{report['id']}",
                    width="stretch",
                ):
                    st.session_state["confirm_delete_report_id"] = report["id"]

            if st.session_state.get("confirm_delete_report_id") == report["id"]:
                st.warning(
                    f"Confirm deletion of **{report['file_name']}**? This cannot be undone."
                )
                c1, c2 = st.columns(2)
                with c1:
                    if st.button(
                        "Yes, Delete Permanently",
                        key=f"confirm_del_yes_{report['id']}",
                        width="stretch",
                    ):
                        deleted = delete_user_report(user["id"], report["id"])
                        st.session_state["confirm_delete_report_id"] = None
                        if deleted:
                            st.success("Report deleted from your history.")
                        st.rerun()
                with c2:
                    if st.button(
                        "Cancel",
                        key=f"confirm_del_no_{report['id']}",
                        width="stretch",
                    ):
                        st.session_state["confirm_delete_report_id"] = None
                        st.rerun()
