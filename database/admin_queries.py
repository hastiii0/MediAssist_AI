"""Role-verified SQLite queries for the MediAssist AI Admin Dashboard.

Privacy & Security Rules:
- Every mutating or privileged query checks that acting_admin_id belongs to an active admin.
- Never returns password hashes, private medical report texts, or private chat message contents.
"""

from pathlib import Path
import sqlite3

from database.db import DB_PATH, get_connection


def _verify_active_admin(conn: sqlite3.Connection, admin_user_id: int) -> bool:
    """Return True only if admin_user_id exists, is active, and has role 'admin'."""
    row = conn.execute(
        "SELECT role, is_active FROM users WHERE id = ?",
        (admin_user_id,),
    ).fetchone()
    if row is None:
        return False
    return row["role"] == "admin" and bool(row["is_active"])


def get_admin_system_stats(
    admin_user_id: int,
    db_path: Path | str | None = None,
) -> dict | None:
    """Return aggregate application counts without exposing private user content."""
    target_db = Path(db_path) if db_path else DB_PATH
    with get_connection(target_db) as conn:
        if not _verify_active_admin(conn, admin_user_id):
            return None

        total_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        active_users = conn.execute(
            "SELECT COUNT(*) FROM users WHERE is_active = 1"
        ).fetchone()[0]
        admin_users = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'admin'"
        ).fetchone()[0]
        total_reports = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        total_chats = conn.execute("SELECT COUNT(*) FROM chat_history").fetchone()[0]
        total_tips = conn.execute("SELECT COUNT(*) FROM health_tips").fetchone()[0]
        total_activities = conn.execute(
            "SELECT COUNT(*) FROM user_activity"
        ).fetchone()[0]

    db_size_kb = round(target_db.stat().st_size / 1024, 1) if target_db.exists() else 0.0

    return {
        "total_users": int(total_users),
        "active_users": int(active_users),
        "inactive_users": int(total_users) - int(active_users),
        "admin_users": int(admin_users),
        "total_reports": int(total_reports),
        "total_chats": int(total_chats),
        "total_tips": int(total_tips),
        "total_activities": int(total_activities),
        "db_size_kb": db_size_kb,
    }


def get_all_users_summary(
    admin_user_id: int,
    db_path: Path | str | None = None,
) -> list[dict] | None:
    """Return safe account metadata and aggregate counts per user (no private content)."""
    with get_connection(db_path) as conn:
        if not _verify_active_admin(conn, admin_user_id):
            return None

        rows = conn.execute(
            """
            SELECT
                u.id,
                u.full_name,
                u.email,
                u.role,
                u.is_active,
                u.created_at,
                (SELECT COUNT(*) FROM reports r WHERE r.user_id = u.id) AS report_count,
                (SELECT COUNT(*) FROM chat_history c WHERE c.user_id = u.id) AS chat_count
            FROM users u
            ORDER BY u.id ASC
            """
        ).fetchall()

    return [
        {
            "id": int(row["id"]),
            "full_name": row["full_name"],
            "email": row["email"],
            "role": row["role"],
            "is_active": bool(row["is_active"]),
            "created_at": row["created_at"],
            "report_count": int(row["report_count"]),
            "chat_count": int(row["chat_count"]),
        }
        for row in rows
    ]


def set_user_active_status(
    admin_user_id: int,
    target_user_id: int,
    is_active: bool,
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Activate or deactivate a user account safely with admin role verification."""
    if admin_user_id == target_user_id and not is_active:
        return False, "You cannot deactivate your own currently signed-in admin account."

    with get_connection(db_path) as conn:
        if not _verify_active_admin(conn, admin_user_id):
            return False, "Unauthorized: active admin privileges are required."

        target = conn.execute(
            "SELECT id, email, role FROM users WHERE id = ?",
            (target_user_id,),
        ).fetchone()
        if target is None:
            return False, "Target user account not found."

        conn.execute(
            "UPDATE users SET is_active = ? WHERE id = ?",
            (1 if is_active else 0, target_user_id),
        )
        conn.commit()

    action = "activated" if is_active else "deactivated"
    return True, f"Account {target['email']} has been {action}."


def set_user_role_by_admin(
    admin_user_id: int,
    target_user_id: int,
    new_role: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Change a user's role ('user' or 'admin') with active admin verification."""
    if new_role not in ("user", "admin"):
        return False, "Role must be 'user' or 'admin'."
    if admin_user_id == target_user_id and new_role != "admin":
        return False, "You cannot remove admin privileges from your own account."

    with get_connection(db_path) as conn:
        if not _verify_active_admin(conn, admin_user_id):
            return False, "Unauthorized: active admin privileges are required."

        cursor = conn.execute(
            "UPDATE users SET role = ? WHERE id = ?",
            (new_role, target_user_id),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return False, "Target user account not found."

    return True, f"Updated user role to '{new_role}'."
