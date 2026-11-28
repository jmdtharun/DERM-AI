
import sqlite3
from pathlib import Path

db_path = Path(__file__).parent / "dermai.db"
conn = sqlite3.connect(db_path)

print("Users:", conn.execute(
    "SELECT COUNT(*) FROM users"
).fetchone()[0])

print("Cases:", conn.execute(
    "SELECT COUNT(*) FROM cases"
).fetchone()[0])

print("Uploaded images:", conn.execute(
    "SELECT COUNT(*) FROM uploaded_images"
).fetchone()[0])

print("\nRegistered accounts:")
for row in conn.execute(
    "SELECT user_id, email, role FROM users"
):
    print(row)

conn.close()
