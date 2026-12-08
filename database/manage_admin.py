"""Interactive CLI helper to create or promote a MediAssist AI admin account.

Never embeds or seeds a public default password in code.
Run: python -m database.manage_admin
"""

import getpass

from database.auth_queries import create_user, update_user_role
from database.db import init_db
from utils.validators import validate_email, validate_full_name, validate_password


def main() -> None:
    """Prompt for admin setup locally via stdin without hardcoding secrets."""
    init_db()
    print("MediAssist AI — Admin Account Manager")
    print("1. Promote an existing registered user to admin")
    print("2. Create a new admin account")
    choice = input("Select an option (1 or 2): ").strip()

    if choice == "1":
        email = input("Existing user email: ").strip()
        ok, msg = validate_email(email)
        if not ok:
            print(f"Error: {msg}")
            return
        success, result_msg = update_user_role(email, "admin")
        print(result_msg if success else f"Error: {result_msg}")
    elif choice == "2":
        full_name = input("Admin full name: ").strip()
        ok, msg = validate_full_name(full_name)
        if not ok:
            print(f"Error: {msg}")
            return
        email = input("Admin email: ").strip()
        ok, msg = validate_email(email)
        if not ok:
            print(f"Error: {msg}")
            return
        password = getpass.getpass("Admin password (8+ chars, letter + number): ")
        confirm = getpass.getpass("Confirm password: ")
        ok, msg = validate_password(password)
        if not ok:
            print(f"Error: {msg}")
            return
        if password != confirm:
            print("Error: Passwords do not match.")
            return
        success, result_msg = create_user(full_name, email, password, role="admin")
        print(result_msg if success else f"Error: {result_msg}")
    else:
        print("Invalid selection.")


if __name__ == "__main__":
    main()
