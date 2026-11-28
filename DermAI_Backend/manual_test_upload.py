import getpass
import io
import requests
from PIL import Image

BASE = "http://127.0.0.1:8000"

email = input("Email: ")
password = getpass.getpass("Password (hidden): ")

# 1. Log in (the token stays inside this script and is never printed)
r = requests.post(f"{BASE}/login", data={"username": email, "password": password})
print("Login:", r.status_code)
if r.status_code != 200:
    print(r.text)
    raise SystemExit

token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 2. Make a small valid PNG in memory
buf = io.BytesIO()
Image.new("RGB", (300, 300), (200, 150, 120)).save(buf, format="PNG")
buf.seek(0)

# 3. Upload it
r = requests.post(
    f"{BASE}/upload",
    headers=headers,
    files={"file": ("test.png", buf, "image/png")},
)
print("Upload code:", r.status_code)
print("Upload body:", r.text)