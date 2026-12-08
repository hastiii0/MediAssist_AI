"""Authenticated medical PDF analysis page."""

import logging
import sqlite3

import streamlit as st

from database.dashboard_queries import record_user_activity
from database.report_queries import save_user_report
from services.report_analyzer import (
    MAX_PDF_SIZE_BYTES,
    extract_medical_parameters,
    extract_pdf_text,
    format_report_summary,
    generate_report_summary,
    get_unavailable_parameters,
    safe_report_filename,
)
from services.groq_service import is_groq_configured
from utils.session import require_authentication
from utils.styles import render_hero_header

logger = logging.getLogger(__name__)


def _render_analysis_result(result: dict) -> None:
    """Render the current user's most recent analysis and its download."""
    st.subheader("Structured report summary")
    if result["saved"]:
        st.success("Analysis complete and saved to your private Report History.")
    else:
        st.warning(
            "The summary was generated but could not be saved to Report History. "
            "Download it now; please try again later to save it."
        )

    st.markdown(result["summary"])
    if result["parameters"]:
        st.markdown("#### Important parameters found")
        st.dataframe(
            [
                {
                    "Parameter": item["parameter"],
                    "Reported value": f"{item['value']} {item['unit']}".strip(),
                    "Reference range in report": item["reference_range"] or "Not stated",
                    "Indicator": (
                        item["status"] if item["reference_range"] else "Not assessed"
                    ),
                    "Simple explanation": item["explanation"],
                }
                for item in result["parameters"]
            ],
            hide_index=True,
            width="stretch",
        )

    unavailable = result.get("unavailable_parameters")
    if unavailable is None:
        unavailable = get_unavailable_parameters(result["parameters"])
    if unavailable:
        st.info(
            "**Parameters not found / unavailable in this report:** "
            + ", ".join(unavailable)
        )

    st.download_button(
        "⬇️ Download summary",
        data=result["summary"],
        file_name=f"{result['file_name'].rsplit('.', 1)[0]}_summary.md",
        mime="text/markdown",
        key=f"download_report_{result['user_id']}",
    )


def render_report_analyzer_page() -> None:
    """Render the logged-in user's PDF analyzer, keeping uploads out of disk storage."""
    user = require_authentication()

    render_hero_header(
        title="📄 Medical Report Analyzer",
        subtitle=(
            "Upload a text-based medical PDF to extract lab parameters and get a structured, "
            "plain-language summary powered by Groq AI."
        ),
        badge_text="Educational, Non-Diagnostic Report Summaries",
    )

    st.warning(
        "This tool does not diagnose conditions or prescribe medication. "
        "Use the summary as general information and discuss your report with a "
        "qualified healthcare professional."
    )
    st.info(
        "Privacy: the original PDF is processed in memory and is not saved. "
        "After you choose Analyze, extracted text is sent to Groq for summarization "
        "and the extracted text and summary are saved in this app's SQLite database "
        "under your account. Do not upload a report unless you are comfortable with this."
    )

    api_ready = is_groq_configured()
    if not api_ready:
        st.error("Groq AI is not configured. Add GROQ_API_KEY to the root .env file.")

    uploaded_file = st.file_uploader(
        "Choose a medical PDF report",
        type=["pdf"],
        accept_multiple_files=False,
        max_upload_size=MAX_PDF_SIZE_BYTES // (1024 * 1024),
        help="PDF only; maximum 10 MB and 100 pages. Scanned/image-only PDFs are not supported.",
    )
    consent = st.checkbox(
        "I understand the extracted report text will be sent to Groq and saved in my private report history.",
        key="report_ai_consent",
    )
    analyze_clicked = st.button(
        "🔍 Analyze medical report",
        disabled=uploaded_file is None or not api_ready or not consent,
        key="analyze_medical_report",
    )

    if analyze_clicked and uploaded_file is not None:
        try:
            file_bytes = uploaded_file.getvalue()
            report_text = extract_pdf_text(file_bytes)
            parameters = extract_medical_parameters(report_text)
            with st.spinner("Extracting and summarizing your report..."):
                result = generate_report_summary(report_text)
            if not result["ok"]:
                st.error(result["error"])
            else:
                file_name = safe_report_filename(uploaded_file.name)
                full_summary = format_report_summary(result["summary"], parameters)
                try:
                    report_id = save_user_report(
                        user_id=user["id"],
                        file_name=file_name,
                        extracted_text=report_text,
                        ai_output=full_summary,
                    )
                    record_user_activity(
                        user_id=user["id"],
                        activity_type="report_analyzed",
                        reference_id=report_id,
                        details=file_name,
                    )
                    saved = True
                except sqlite3.Error:
                    logger.exception("Could not save analyzed report for user %s", user["id"])
                    saved = False

                st.session_state["report_analysis_result"] = {
                    "user_id": user["id"],
                    "file_name": file_name,
                    "summary": full_summary,
                    "parameters": parameters,
                    "unavailable_parameters": get_unavailable_parameters(parameters),
                    "saved": saved,
                }
        except ValueError as exc:
            st.error(str(exc))

    result = st.session_state.get("report_analysis_result")
    if result and result.get("user_id") == user["id"]:
        _render_analysis_result(result)
