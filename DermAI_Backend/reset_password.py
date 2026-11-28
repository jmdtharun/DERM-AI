
import sqlite3
from pathlib import Path
from getpass import getpass
from pwdlib import PasswordHash

db_path = Path(__file__).resolve().parent / "dermai.db"
password_hash = PasswordHash.recommended()

with sqlite3.connect(db_path) as conn:
    email = input("Enter your registered email: ").strip().lower()

    user = conn.execute(
        "SELECT user_id FROM users WHERE email = ?",
        (email,),
    ).fetchone()

    if user is None:
        print("Email not found. Check the email from find_account.py.")
    else:
        password = getpass("Enter your new password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
        else:
            confirm = getpass("Confirm your new password: ")

            if password != confirm:
                print("Passwords do not match.")
            else:
                hashed = password_hash.hash(password)

                conn.execute(
                    "UPDATE users SET password_hash = ? WHERE user_id = ?",
                    (hashed, user[0]),
                )
                print("Password reset successfully!")
                print("You can now log in to DermAI.")
