"""SQLite queries for private, per-user medical report analysis."""

from pathlib import Path

from database.db import get_connection


def save_user_report(
    user_id: int,
    file_name: str,
    extracted_text: str,
    ai_output: str,
    db_path: Path | str | None = None,
) -> int:
    """Save report text and summary for one user; never store the uploaded PDF."""
    if user_id <= 0:
        raise ValueError("A valid user ID is required to save a report.")
    if not extracted_text.strip() or not ai_output.strip():
        raise ValueError("Extracted report text and summary are required.")

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO reports (user_id, file_name, report_type, extracted_text, ai_output)
            VALUES (?, ?, 'pdf_analysis', ?, ?)
            """,
            (user_id, file_name[:120], extracted_text, ai_output),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_user_report_by_id(
    user_id: int,
    report_id: int,
    db_path: Path | str | None = None,
) -> dict | None:
    """Fetch a single saved report only if it belongs to user_id."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, user_id, file_name, report_type, extracted_text, ai_output, created_at
            FROM reports
            WHERE id = ? AND user_id = ?
            """,
            (report_id, user_id),
        ).fetchone()
    return dict(row) if row is not None else None


def delete_user_report(
    user_id: int,
    report_id: int,
    db_path: Path | str | None = None,
) -> bool:
    """Delete one saved report belonging strictly to user_id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM reports WHERE id = ? AND user_id = ?",
            (report_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def delete_all_user_reports(
    user_id: int,
    db_path: Path | str | None = None,
) -> int:
    """Delete all saved reports belonging strictly to user_id and return count."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM reports WHERE user_id = ?",
            (user_id,),
        )
        conn.commit()
        return int(cursor.rowcount)
