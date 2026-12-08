"""Input validation helper functions for MediAssist AI forms."""

import re

EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_full_name(full_name: str) -> tuple[bool, str]:
    """Validate that a user's full name is present and within reasonable bounds."""
    cleaned = full_name.strip()
    if not cleaned:
        return False, "Please enter your full name."
    if len(cleaned) < 2:
        return False, "Full name must be at least 2 characters long."
    if len(cleaned) > 80:
        return False, "Full name must be 80 characters or fewer."
    return True, ""


def validate_email(email: str) -> tuple[bool, str]:
    """Validate email format."""
    cleaned = email.strip()
    if not cleaned:
        return False, "Please enter your email address."
    if not EMAIL_PATTERN.match(cleaned):
        return False, "Please enter a valid email address (for example, name@example.com)."
    return True, ""


def validate_password(password: str) -> tuple[bool, str]:
    """Validate password strength and bcrypt 72-byte limit."""
    if not password:
        return False, "Please enter a password."
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password.encode("utf-8")) > 72:
        return False, "Password must be 72 bytes or fewer."
    if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
        return False, "Password must include at least one letter and one number."
    return True, ""


def validate_registration_form(
    full_name: str,
    email: str,
    password: str,
    confirm_password: str,
) -> tuple[bool, str]:
    """Run all validation checks for the registration form."""
    checks = [
        validate_full_name(full_name),
        validate_email(email),
        validate_password(password),
    ]
    for is_valid, error_message in checks:
        if not is_valid:
            return False, error_message

    if password != confirm_password:
        return False, "Passwords do not match. Please re-enter them."

    return True, ""


def validate_login_form(email: str, password: str) -> tuple[bool, str]:
    """Run basic validation checks for the login form."""
    is_valid, error_message = validate_email(email)
    if not is_valid:
        return False, error_message
    if not password:
        return False, "Please enter your password."
    return True, ""


def validate_phone(phone: str) -> tuple[bool, str]:
    """Validate an optional phone number (7 to 15 digits if provided)."""
    cleaned = phone.strip()
    if not cleaned:
        return True, ""
    digits = [ch for ch in cleaned if ch.isdigit()]
    if len(digits) < 7 or len(digits) > 15:
        return False, "Phone number must contain between 7 and 15 digits."
    if not re.match(r"^[0-9+\-\s()]+$", cleaned):
        return False, "Phone number can only include digits, spaces, +, -, and parentheses."
    return True, ""


def validate_age(age: int | None) -> tuple[bool, str]:
    """Validate optional user age (1 to 120)."""
    if age is None or age == 0:
        return True, ""
    if age < 1 or age > 120:
        return False, "Please enter a valid age between 1 and 120."
    return True, ""


def validate_profile_form(
    full_name: str,
    phone: str,
    age: int | None,
    emergency_contact: str,
) -> tuple[bool, str]:
    """Validate editable fields on the User Profile form."""
    checks = [
        validate_full_name(full_name),
        validate_phone(phone),
        validate_age(age),
        validate_phone(emergency_contact),
    ]
    for is_valid, error_msg in checks:
        if not is_valid:
            return False, error_msg
    return True, ""


def validate_password_change_form(
    current_password: str,
    new_password: str,
    confirm_new_password: str,
) -> tuple[bool, str]:
    """Validate fields for changing an account password."""
    if not current_password:
        return False, "Please enter your current password."
    is_valid, error_msg = validate_password(new_password)
    if not is_valid:
        return False, error_msg
    if new_password != confirm_new_password:
        return False, "New passwords do not match. Please re-enter them."
    if current_password == new_password:
        return False, "New password must be different from your current password."
    return True, ""


def validate_symptom_form(
    symptom_name: str,
    duration: str,
    severity: str,
    additional_description: str = "",
) -> tuple[bool, str]:
    """Validate inputs on the AI Symptom Information Assistant form."""
    clean_symptom = symptom_name.strip()
    if not clean_symptom:
        return False, "Please enter a symptom name."
    if len(clean_symptom) < 2:
        return False, "Symptom name must be at least 2 characters long."
    if len(clean_symptom) > 120:
        return False, "Symptom name must be 120 characters or fewer."

    if not duration.strip():
        return False, "Please select or enter the symptom duration."
    if severity.strip() not in ("Mild", "Moderate", "Severe"):
        return False, "Please select a valid severity level (Mild, Moderate, or Severe)."
    if len(additional_description.strip()) > 1000:
        return False, "Additional description must be 1,000 characters or fewer."
    return True, ""
