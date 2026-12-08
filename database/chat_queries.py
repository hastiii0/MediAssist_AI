"""SQLite queries for per-user AI Healthcare Chat history."""

from pathlib import Path
from database.db import get_connection


def save_chat_message(
    user_id: int,
    role: str,
    message: str,
    db_path: Path | str | None = None,
) -> bool:
    """Persist a single chat turn ('user' or 'assistant') for the given user."""
    if role not in ("user", "assistant"):
        return False

    clean_message = message.strip()
    if not clean_message:
        return False

    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO chat_history (user_id, role, message)
            VALUES (?, ?, ?)
            """,
            (user_id, role, clean_message),
        )
        conn.commit()
    return True


def get_user_chat_history(
    user_id: int,
    limit: int = 50,
    db_path: Path | str | None = None,
) -> list[dict]:
    """Fetch chat messages belonging strictly to user_id in chronological order."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, role, message, created_at
            FROM (
                SELECT id, user_id, role, message, created_at
                FROM chat_history
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (user_id, limit),
        ).fetchall()

    return [dict(row) for row in rows]


def clear_user_chat_history(
    user_id: int,
    db_path: Path | str | None = None,
) -> int:
    """Delete chat history strictly for the given user_id and return deleted row count."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM chat_history WHERE user_id = ?",
            (user_id,),
        )
        conn.commit()
        return int(cursor.rowcount)


def delete_chat_message(
    user_id: int,
    message_id: int,
    db_path: Path | str | None = None,
) -> bool:
    """Delete a single chat message belonging strictly to user_id."""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM chat_history WHERE id = ? AND user_id = ?",
            (message_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0


def get_recent_user_chats(
    user_id: int,
    limit: int = 5,
    db_path: Path | str | None = None,
) -> list[dict]:
    """Fetch most recent chat turns for user_id in newest-first order."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, user_id, role, message, created_at
            FROM chat_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def search_user_chat_history(
    user_id: int,
    search_term: str = "",
    role_filter: str = "All",
    limit: int = 200,
    db_path: Path | str | None = None,
) -> list[dict]:
    """Search and filter a user's chat history in chronological order."""
    query_parts = [
        "SELECT id, user_id, role, message, created_at FROM chat_history WHERE user_id = ?"
    ]
    params: list[object] = [user_id]

    if role_filter in ("user", "assistant"):
        query_parts.append("AND role = ?")
        params.append(role_filter)

    clean_search = search_term.strip()
    if clean_search:
        query_parts.append("AND LOWER(message) LIKE ?")
        params.append(f"%{clean_search.lower()}%")

    query_parts.append("ORDER BY id DESC LIMIT ?")
    params.append(limit)

    sql = f"SELECT id, user_id, role, message, created_at FROM ({' '.join(query_parts)}) ORDER BY id ASC"
    with get_connection(db_path) as conn:
        rows = conn.execute(sql, tuple(params)).fetchall()
    return [dict(row) for row in rows]
