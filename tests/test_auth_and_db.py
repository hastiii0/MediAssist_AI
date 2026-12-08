"""Automated pytest tests for authentication, SQLite database, privacy isolation, and validators."""

from pathlib import Path
import pytest

from database.auth_queries import (
    authenticate_user,
    change_user_password,
    create_user,
    get_user_by_id,
    update_user_profile,
)
from database.chat_queries import (
    clear_user_chat_history,
    delete_chat_message,
    get_recent_user_chats,
    get_user_chat_history,
    save_chat_message,
    search_user_chat_history,
)
from database.dashboard_queries import (
    calculate_profile_completion,
    get_health_tip_categories,
    get_health_tips,
    get_user_dashboard_stats,
    get_user_reports,
    record_tip_view,
)
from database.db import get_connection, init_db
from database.report_queries import (
    delete_all_user_reports,
    delete_user_report,
    get_user_report_by_id,
    save_user_report,
)
from utils.validators import (
    validate_login_form,
    validate_password_change_form,
    validate_profile_form,
    validate_registration_form,
    validate_symptom_form,
)


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test_mediassist.db"
    init_db(db_path)
    return db_path


def test_registration_login_duplicate_and_password_security(temp_db: Path):
    ok, msg = create_user("Aarav Sharma", "aarav@example.com", "Health123", db_path=temp_db)
    assert ok is True
    assert "created" in msg.lower()

    # Duplicate email prevented (case-insensitive)
    ok_dup, dup_msg = create_user("Aarav Copy", "AARAV@example.com", "Health123", db_path=temp_db)
    assert ok_dup is False
    assert "already exists" in dup_msg.lower()

    # Password is never stored in plain text
    with get_connection(temp_db) as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE email = ?", ("aarav@example.com",)
        ).fetchone()
    assert row is not None
    assert row["password_hash"] != "Health123"
    assert row["password_hash"].startswith("$2")

    # Incorrect password fails
    ok_bad, bad_user, bad_msg = authenticate_user("aarav@example.com", "WrongPass1", db_path=temp_db)
    assert ok_bad is False
    assert bad_user is None
    assert "invalid" in bad_msg.lower()

    # Correct login succeeds
    ok_good, user, _ = authenticate_user("aarav@example.com", "Health123", db_path=temp_db)
    assert ok_good is True
    assert user is not None
    assert user["email"] == "aarav@example.com"
    assert "password_hash" not in user


def test_profile_update_completion_and_password_change(temp_db: Path):
    create_user("Priya Nair", "priya@example.com", "Secure99", db_path=temp_db)
    _, user, _ = authenticate_user("priya@example.com", "Secure99", db_path=temp_db)
    assert user is not None

    initial_completion = calculate_profile_completion(user)
    ok_upd, updated, _ = update_user_profile(
        user_id=user["id"],
        full_name="Priya Nair",
        phone="+91 9876543210",
        age=29,
        gender="Female",
        blood_group="O+",
        emergency_contact="+91 9123456789",
        db_path=temp_db,
    )
    assert ok_upd is True
    assert updated is not None
    assert calculate_profile_completion(updated) == 100
    assert calculate_profile_completion(updated) > initial_completion

    # Wrong current password fails
    ok_pw_bad, _ = change_user_password(user["id"], "WrongOld1", "NewPass123", db_path=temp_db)
    assert ok_pw_bad is False

    # Correct current password succeeds
    ok_pw_good, _ = change_user_password(user["id"], "Secure99", "NewPass123", db_path=temp_db)
    assert ok_pw_good is True
    ok_login_new, _, _ = authenticate_user("priya@example.com", "NewPass123", db_path=temp_db)
    assert ok_login_new is True


def test_health_tips_categories_migration_and_view_tracking(temp_db: Path):
    # Re-running init_db must not duplicate health tips
    init_db(temp_db)
    categories = set(get_health_tip_categories(db_path=temp_db))
    expected = {
        "Nutrition",
        "Hydration",
        "Sleep",
        "Exercise",
        "Mental Wellness",
        "Personal Hygiene",
        "Preventive Healthcare",
    }
    assert expected.issubset(categories)

    tips = get_health_tips(search_query="water", db_path=temp_db)
    assert len(tips) >= 1

    create_user("Rohan Verma", "rohan@example.com", "Pass1234", db_path=temp_db)
    _, user, _ = authenticate_user("rohan@example.com", "Pass1234", db_path=temp_db)
    assert user is not None

    tip_id = tips[0]["id"]
    assert record_tip_view(user["id"], tip_id, db_path=temp_db) is True
    assert record_tip_view(user["id"], tip_id, db_path=temp_db) is False  # deduplicated

    stats = get_user_dashboard_stats(user["id"], user, db_path=temp_db)
    assert stats["tips_viewed_count"] == 1


def test_report_and_chat_history_user_isolation_and_deletion(temp_db: Path):
    create_user("User One", "u1@example.com", "Pass1234", db_path=temp_db)
    create_user("User Two", "u2@example.com", "Pass1234", db_path=temp_db)
    _, u1, _ = authenticate_user("u1@example.com", "Pass1234", db_path=temp_db)
    _, u2, _ = authenticate_user("u2@example.com", "Pass1234", db_path=temp_db)
    assert u1 and u2

    r1_id = save_user_report(u1["id"], "cbc_u1.pdf", "Hemoglobin 13.5", "Summary U1", db_path=temp_db)
    save_user_report(u2["id"], "cbc_u2.pdf", "Hemoglobin 14.0", "Summary U2", db_path=temp_db)

    # Cross-user access & delete blocked
    assert get_user_report_by_id(u2["id"], r1_id, db_path=temp_db) is None
    assert delete_user_report(u2["id"], r1_id, db_path=temp_db) is False
    assert len(get_user_reports(u1["id"], db_path=temp_db)) == 1

    # Owner delete works
    assert delete_user_report(u1["id"], r1_id, db_path=temp_db) is True
    assert get_user_reports(u1["id"], db_path=temp_db) == []
    assert len(get_user_reports(u2["id"], db_path=temp_db)) == 1
    assert delete_all_user_reports(u2["id"], db_path=temp_db) == 1

    # Chat history isolation
    save_chat_message(u1["id"], "user", "What is vitamin D?", db_path=temp_db)
    save_chat_message(u1["id"], "assistant", "Vitamin D supports bone health.", db_path=temp_db)
    save_chat_message(u2["id"], "user", "Private user 2 message", db_path=temp_db)

    u1_chats = get_user_chat_history(u1["id"], db_path=temp_db)
    assert len(u1_chats) == 2
    assert len(get_recent_user_chats(u1["id"], limit=5, db_path=temp_db)) == 2
    assert len(search_user_chat_history(u1["id"], search_term="vitamin", db_path=temp_db)) == 2
    assert delete_chat_message(u2["id"], u1_chats[0]["id"], db_path=temp_db) is False
    assert delete_chat_message(u1["id"], u1_chats[0]["id"], db_path=temp_db) is True
    assert clear_user_chat_history(u1["id"], db_path=temp_db) == 1
    assert len(get_user_chat_history(u2["id"], db_path=temp_db)) == 1


def test_form_validators():
    assert validate_registration_form("A", "a@b.com", "Pass1234", "Pass1234")[0] is False
    assert validate_registration_form("Aarav", "bad-email", "Pass1234", "Pass1234")[0] is False
    assert validate_registration_form("Aarav", "a@b.com", "short1", "short1")[0] is False
    assert validate_registration_form("Aarav", "a@b.com", "Pass1234", "Mismatch1")[0] is False
    assert validate_registration_form("Aarav", "a@b.com", "Pass1234", "Pass1234")[0] is True

    assert validate_login_form("bad", "x")[0] is False
    assert validate_login_form("a@b.com", "")[0] is False
    assert validate_profile_form("Aarav", "123", 25, "")[0] is False
    assert validate_profile_form("Aarav", "+91 9876543210", 25, "")[0] is True
    assert validate_password_change_form("Old12345", "Old12345", "Old12345")[0] is False
    assert validate_symptom_form("", "1 to 3 days", "Mild")[0] is False
    assert validate_symptom_form("Headache", "1 to 3 days", "Moderate", "Mild tension")[0] is True
