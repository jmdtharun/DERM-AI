import getpass
import requests

BASE = "http://127.0.0.1:8000"

email = input("Email: ")
password = getpass.getpass("Password (hidden): ")

r = requests.post(f"{BASE}/login", data={"username": email, "password": password})
print("Login:", r.status_code)
if r.status_code != 200:
    raise SystemExit

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

# Owner of case 4 (should be 200)
r = requests.get(f"{BASE}/cases/4", headers=headers)
print("GET /cases/4:", r.status_code)
print(r.text)

# A case ID that does not exist (should be 404)
r = requests.get(f"{BASE}/cases/99999", headers=headers)
print("GET /cases/99999:", r.status_code)
print(r.text)