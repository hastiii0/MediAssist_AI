"""SQLite queries for the User Dashboard, Health Tips, and Report History."""

from pathlib import Path
from database.db import get_connection


def calculate_profile_completion(user: dict) -> int:
    """Compute a simple percentage (0-100) showing how complete the user's profile is."""
    fields = [
        bool(user.get("full_name")),
        bool(user.get("email")),
        bool(user.get("phone")),
        user.get("age") is not None and int(user["age"]) > 0,
        bool(user.get("gender")) and user.get("gender") != "Prefer not to say",
        bool(user.get("blood_group")) and user.get("blood_group") != "Unknown",
        bool(user.get("emergency_contact")),
    ]
    completed = sum(1 for item in fields if item)
    return int(round((completed / len(fields)) * 100))


def record_user_activity(
    user_id: int,
    activity_type: str,
    reference_id: int | None = None,
    details: str = "",
    db_path: Path | str | None = None,
) -> bool:
    """Log a user-scoped activity entry (e.g., tip_view, report_analyzed, symptom_check)."""
    if user_id <= 0 or not activity_type.strip():
        return False

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO user_activity (user_id, activity_type, reference_id, details)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, activity_type.strip()[:50], reference_id, details.strip()[:200]),
        )
        conn.commit()
    return True


def record_tip_view(
    user_id: int,
    tip_id: int,
    db_path: Path | str | None = None,
) -> bool:
    """Record that a user viewed a health tip (deduplicated per user and tip)."""
    if user_id <= 0 or tip_id <= 0:
        return False

    with get_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT id FROM user_activity
            WHERE user_id = ? AND activity_type = 'tip_view' AND reference_id = ?
            LIMIT 1
            """,
            (user_id, tip_id),
        ).fetchone()
        if existing is not None:
            return False

        conn.execute(
            """
            INSERT INTO user_activity (user_id, activity_type, reference_id, details)
            VALUES (?, 'tip_view', ?, '')
            """,
            (user_id, tip_id),
        )
        conn.commit()
    return True


def get_viewed_tip_ids(
    user_id: int,
    db_path: Path | str | None = None,
) -> set[int]:
    """Return the set of health tip IDs viewed by the given user."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT DISTINCT reference_id
            FROM user_activity
            WHERE user_id = ? AND activity_type = 'tip_view' AND reference_id IS NOT NULL
            """,
            (user_id,),
        ).fetchall()
    return {int(row["reference_id"]) for row in rows}


def get_user_dashboard_stats(
    user_id: int,
    user: dict,
    db_path: Path | str | None = None,
) -> dict:
    """Return user-specific counts and statistics for the dashboard cards."""
    with get_connection(db_path) as conn:
        reports_count = conn.execute(
            "SELECT COUNT(*) FROM reports WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        chats_count = conn.execute(
            "SELECT COUNT(*) FROM chat_history WHERE user_id = ?",
            (user_id,),
        ).fetchone()[0]
        tips_count = conn.execute(
            "SELECT COUNT(*) FROM health_tips"
        ).fetchone()[0]
        tips_viewed_count = conn.execute(
            """
            SELECT COUNT(DISTINCT reference_id)
            FROM user_activity
            WHERE user_id = ? AND activity_type = 'tip_view' AND reference_id IS NOT NULL
            """,
            (user_id,),
        ).fetchone()[0]

    return {
        "reports_count": int(reports_count),
        "chats_count": int(chats_count),
        "tips_count": int(tips_count),
        "tips_viewed_count": int(tips_viewed_count),
        "profile_completion": calculate_profile_completion(user),
    }


def get_user_reports(
    user_id: int,
    report_type: str | None = None,
    search_query: str = "",
    db_path: Path | str | None = None,
) -> list[dict]:
    """Fetch saved reports belonging strictly to the given user_id."""
    query_parts = [
        "SELECT id, user_id, file_name, report_type, extracted_text, ai_output, created_at",
        "FROM reports WHERE user_id = ?",
    ]
    params: list[object] = [user_id]

    if report_type and report_type != "All":
        query_parts.append("AND report_type = ?")
        params.append(report_type)

    clean_search = search_query.strip()
    if clean_search:
        query_parts.append("AND (LOWER(file_name) LIKE ? OR LOWER(ai_output) LIKE ?)")
        pattern = f"%{clean_search.lower()}%"
        params.extend([pattern, pattern])

    query_parts.append("ORDER BY created_at DESC, id DESC")

    with get_connection(db_path) as conn:
        rows = conn.execute(" ".join(query_parts), tuple(params)).fetchall()

    return [dict(row) for row in rows]


def get_health_tips(
    category: str | None = None,
    search_query: str = "",
    db_path: Path | str | None = None,
) -> list[dict]:
    """Fetch general wellness health tips, optionally filtered by category and keyword."""
    query_parts = ["SELECT id, category, title, content, created_at FROM health_tips WHERE 1=1"]
    params: list[object] = []

    if category and category != "All":
        query_parts.append("AND category = ?")
        params.append(category)

    clean_search = search_query.strip()
    if clean_search:
        query_parts.append(
            "AND (LOWER(title) LIKE ? OR LOWER(content) LIKE ? OR LOWER(category) LIKE ?)"
        )
        pattern = f"%{clean_search.lower()}%"
        params.extend([pattern, pattern, pattern])

    query_parts.append("ORDER BY id ASC")

    with get_connection(db_path) as conn:
        rows = conn.execute(" ".join(query_parts), tuple(params)).fetchall()

    return [dict(row) for row in rows]


def get_health_tip_categories(db_path: Path | str | None = None) -> list[str]:
    """Return sorted distinct categories from the health_tips table."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT category FROM health_tips ORDER BY category ASC"
        ).fetchall()
    return [row["category"] for row in rows]
