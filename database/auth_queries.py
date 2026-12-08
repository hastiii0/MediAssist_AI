"""Database queries and bcrypt password security for user authentication & profiles."""

from pathlib import Path
import sqlite3
import bcrypt

from database.db import get_connection


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using bcrypt with a random salt."""
    password_bytes = plain_password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            stored_hash.encode("utf-8"),
        )
    except ValueError:
        return False


def _row_to_safe_user(row: sqlite3.Row) -> dict:
    """Convert a database user row into a safe dictionary (without password_hash)."""
    return {
        "id": row["id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "role": row["role"],
        "is_active": bool(row["is_active"]),
        "phone": row["phone"] or "",
        "age": row["age"],
        "gender": row["gender"] or "",
        "blood_group": row["blood_group"] or "",
        "emergency_contact": row["emergency_contact"] or "",
        "created_at": row["created_at"],
    }


def create_user(
    full_name: str,
    email: str,
    password: str,
    role: str = "user",
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Register a new user using parameterized SQL and bcrypt password hashing."""
    if role not in ("user", "admin"):
        return False, "Invalid user role specified."

    clean_name = full_name.strip()
    clean_email = email.strip().lower()
    password_hash = hash_password(password)

    try:
        with get_connection(db_path) as conn:
            existing = conn.execute(
                "SELECT id FROM users WHERE email = ?",
                (clean_email,),
            ).fetchone()
            if existing is not None:
                return False, "An account with this email already exists."

            conn.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
                """,
                (clean_name, clean_email, password_hash, role),
            )
            conn.commit()
        return True, "Account created successfully! You can now log in."
    except sqlite3.IntegrityError:
        return False, "An account with this email already exists."


def authenticate_user(
    email: str,
    password: str,
    db_path: Path | str | None = None,
) -> tuple[bool, dict | None, str]:
    """Verify login credentials and return (success, safe_user_dict, message)."""
    clean_email = email.strip().lower()

    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, full_name, email, password_hash, role, is_active,
                   phone, age, gender, blood_group, emergency_contact, created_at
            FROM users
            WHERE email = ?
            """,
            (clean_email,),
        ).fetchone()

    if row is None:
        return False, None, "Invalid email or password."

    if not verify_password(password, row["password_hash"]):
        return False, None, "Invalid email or password."

    if not bool(row["is_active"]):
        return False, None, "Your account is currently deactivated. Please contact support."

    return True, _row_to_safe_user(row), "Login successful!"


def get_user_by_id(
    user_id: int,
    db_path: Path | str | None = None,
) -> dict | None:
    """Fetch a user's safe profile details by ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, full_name, email, role, is_active,
                   phone, age, gender, blood_group, emergency_contact, created_at
            FROM users
            WHERE id = ?
            """,
            (user_id,),
        ).fetchone()

    if row is None:
        return None
    return _row_to_safe_user(row)


def update_user_profile(
    user_id: int,
    full_name: str,
    phone: str,
    age: int | None,
    gender: str,
    blood_group: str,
    emergency_contact: str,
    db_path: Path | str | None = None,
) -> tuple[bool, dict | None, str]:
    """Update editable profile fields for the given user ID."""
    clean_name = full_name.strip()
    clean_phone = phone.strip()
    clean_gender = gender.strip()
    clean_blood_group = blood_group.strip()
    clean_emergency = emergency_contact.strip()

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE users
            SET full_name = ?,
                phone = ?,
                age = ?,
                gender = ?,
                blood_group = ?,
                emergency_contact = ?
            WHERE id = ?
            """,
            (
                clean_name,
                clean_phone,
                age,
                clean_gender,
                clean_blood_group,
                clean_emergency,
                user_id,
            ),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return False, None, "User account could not be found."

    updated_user = get_user_by_id(user_id, db_path=db_path)
    return True, updated_user, "Profile details updated successfully!"


def change_user_password(
    user_id: int,
    current_password: str,
    new_password: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Verify the current password and securely update to a new bcrypt hash."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()

        if row is None:
            return False, "User account not found."

        if not verify_password(current_password, row["password_hash"]):
            return False, "Current password is incorrect."

        new_hash = hash_password(new_password)
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash, user_id),
        )
        conn.commit()

    return True, "Password updated successfully!"


def update_user_role(
    email: str,
    new_role: str,
    db_path: Path | str | None = None,
) -> tuple[bool, str]:
    """Update a user's role ('user' or 'admin') for role-based access management."""
    if new_role not in ("user", "admin"):
        return False, "Role must be 'user' or 'admin'."

    clean_email = email.strip().lower()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET role = ? WHERE email = ?",
            (new_role, clean_email),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return False, "No user found with that email address."

    return True, f"Updated role for {clean_email} to '{new_role}'."
