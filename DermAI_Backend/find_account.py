
import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parent / "dermai.db"

with sqlite3.connect(db_path) as conn:
    users = conn.execute(
        "SELECT user_id, email FROM users"
    ).fetchall()

if users:
    print("\nRegistered DermAI accounts:")
    for user_id, email in users:
        print(f"User ID: {user_id} | Email: {email}")
else:
    print("No registered accounts found in this database.")
