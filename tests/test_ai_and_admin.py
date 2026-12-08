"""Automated pytest tests for Groq AI integration, symptom assistant, PDF parameters, and admin security."""

from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from groq import APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError

from database.admin_queries import (
    get_admin_system_stats,
    get_all_users_summary,
    set_user_active_status,
    set_user_role_by_admin,
)
from database.auth_queries import authenticate_user, create_user
from database.db import init_db
from database.report_queries import save_user_report
from services.groq_service import generate_healthcare_chat_response
from services.report_analyzer import (
    extract_medical_parameters,
    extract_pdf_text,
    format_report_summary,
    get_unavailable_parameters,
)
from services.symptom_service import detect_emergency_symptoms, generate_symptom_information


def _fake_groq_client(reply_text: str):
    class FakeMessage:
        content = reply_text

    class FakeChoice:
        message = FakeMessage()

    class FakeCompletion:
        choices = [FakeChoice()]

    client = type("FakeClient", (), {})()
    client.chat = type("FakeChat", (), {})()
    client.chat.completions = type("FakeCompletions", (), {})()
    client.chat.completions.create = lambda **kwargs: FakeCompletion()
    return client


def test_extended_medical_parameters_and_unavailable_detection():
    report_text = "\n".join(
        [
            "Hemoglobin A1c 6.1 % (4.0 - 5.6)",
            "Hemoglobin 13.4 g/dL (12.0 - 16.0)",
            "Total Cholesterol 215 mg/dL (< 200)",
            "LDL Cholesterol 135 mg/dL (< 100)",
            "25-OH Vitamin D 22 ng/mL (30 - 100)",
            "TSH 2.4 mIU/L (0.4 - 4.0)",
            "Free T4 1.2 ng/dL (0.8 - 1.8)",
        ]
    )
    params = extract_medical_parameters(report_text)
    by_name = {p["parameter"]: p for p in params}

    # Hemoglobin must NOT capture Hemoglobin A1c's value
    assert by_name["Hemoglobin"]["value"] == "13.4"
    assert by_name["Hemoglobin"]["status"] == "Normal"
    assert by_name["Cholesterol"]["value"] == "215"
    assert by_name["Cholesterol"]["status"] == "High"
    assert by_name["LDL Cholesterol"]["status"] == "High"
    assert by_name["Vitamin D"]["value"] == "22"
    assert by_name["Vitamin D"]["status"] == "Low"
    assert by_name["TSH"]["value"] == "2.4"
    assert by_name["TSH"]["status"] == "Normal"
    assert by_name["Free T4 / T4"]["value"] == "1.2"

    unavailable = get_unavailable_parameters(params)
    assert set(unavailable) == {"WBC", "RBC", "Platelets", "Glucose"}

    formatted = format_report_summary("## Overall summary\nTest summary.", params)
    assert "Parameters not found / unavailable in this report" in formatted
    assert "WBC, RBC, Platelets, Glucose" in formatted


def test_corrupted_pdf_is_rejected_cleanly():
    with pytest.raises(ValueError, match="could not be read"):
        extract_pdf_text(b"%PDF-1.4\ncorrupted-binary-content")


def test_chatbot_and_groq_error_handling():
    # Empty prompt
    res_empty = generate_healthcare_chat_response("   ", api_key="test-key")
    assert res_empty["ok"] is False

    # Missing key
    res_missing = generate_healthcare_chat_response("What is hydration?", api_key="")
    assert res_missing["ok"] is False
    assert "GROQ_API_KEY" in res_missing["error"]

    # Successful mocked response
    with patch("services.groq_service.Groq", return_value=_fake_groq_client("Drink water steadily.")):
        res_ok = generate_healthcare_chat_response("What is hydration?", api_key="test-key")
    assert res_ok["ok"] is True
    assert "Drink water" in res_ok["reply"]

    # RateLimitError / APITimeoutError / APIConnectionError / AuthenticationError
    req = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    resp_401 = httpx.Response(401, request=req)
    resp_429 = httpx.Response(429, request=req)

    for exc_obj, expected_text in [
        (AuthenticationError("bad key", response=resp_401, body=None), "authentication failed"),
        (RateLimitError("rate limit", response=resp_429, body=None), "rate limit"),
        (APITimeoutError(request=req), "timed out"),
        (APIConnectionError(request=req), "network error"),
    ]:
        bad_client = type("BadClient", (), {})()
        bad_client.chat = type("BadChat", (), {})()
        bad_client.chat.completions = type("BadCompletions", (), {})()

        def _raiser(_exc=exc_obj, **kwargs):
            raise _exc

        bad_client.chat.completions.create = _raiser
        with patch("services.groq_service.Groq", return_value=bad_client):
            err_res = generate_healthcare_chat_response("Hello", api_key="test-key")
        assert err_res["ok"] is False
        assert expected_text in err_res["error"].lower()


def test_symptom_assistant_emergency_detection_and_generation():
    flags = detect_emergency_symptoms("Chest pain", "Severe", "with shortness of breath")
    assert "Chest pain or tightness" in flags
    assert "Shortness of breath" in flags

    bad = generate_symptom_information("", "1 to 3 days", "Mild", api_key="test-key")
    assert bad["ok"] is False

    with patch(
        "services.groq_service.Groq",
        return_value=_fake_groq_client("## General Information About This Symptom\nEducational notes."),
    ):
        ok_res = generate_symptom_information(
            symptom_name="Chest pain",
            duration="Less than 24 hours",
            severity="Severe",
            additional_description="Started suddenly",
            api_key="test-key",
        )
    assert ok_res["ok"] is True
    assert len(ok_res["emergency_flags"]) >= 1
    assert "Educational notes" in ok_res["content"]


def test_admin_authorization_and_privacy_protection(tmp_path: Path):
    db_path = tmp_path / "admin_test.db"
    init_db(db_path)

    create_user("Normal User", "user@example.com", "UserPass1", role="user", db_path=db_path)
    create_user("Admin User", "admin@example.com", "AdminPass1", role="admin", db_path=db_path)

    _, normal_user, _ = authenticate_user("user@example.com", "UserPass1", db_path=db_path)
    _, admin_user, _ = authenticate_user("admin@example.com", "AdminPass1", db_path=db_path)
    assert normal_user and admin_user

    save_user_report(
        normal_user["id"],
        "secret_lab.pdf",
        "SENSITIVE PRIVATE REPORT CONTENT",
        "SENSITIVE PRIVATE SUMMARY",
        db_path=db_path,
    )

    # Normal user must be denied all admin queries
    assert get_admin_system_stats(normal_user["id"], db_path=db_path) is None
    assert get_all_users_summary(normal_user["id"], db_path=db_path) is None
    ok_unauth, _ = set_user_active_status(normal_user["id"], admin_user["id"], False, db_path=db_path)
    assert ok_unauth is False

    # Admin gets aggregate counts and safe user metadata ONLY (no private medical text)
    stats = get_admin_system_stats(admin_user["id"], db_path=db_path)
    assert stats is not None
    assert stats["total_users"] == 2
    assert stats["total_reports"] == 1

    summary_rows = get_all_users_summary(admin_user["id"], db_path=db_path)
    assert summary_rows is not None
    serialized = str(summary_rows)
    assert "SENSITIVE PRIVATE" not in serialized
    assert "password_hash" not in serialized

    # Self-deactivation and self-demotion blocked
    assert set_user_active_status(admin_user["id"], admin_user["id"], False, db_path=db_path)[0] is False
    assert set_user_role_by_admin(admin_user["id"], admin_user["id"], "user", db_path=db_path)[0] is False

    # Deactivating normal user blocks their login
    assert set_user_active_status(admin_user["id"], normal_user["id"], False, db_path=db_path)[0] is True
    ok_deactivated, _, msg_deact = authenticate_user("user@example.com", "UserPass1", db_path=db_path)
    assert ok_deactivated is False
    assert "deactivated" in msg_deact.lower()
