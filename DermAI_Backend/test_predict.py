import os
import sys
import json
from pathlib import Path
import requests

BASE_URL = os.getenv("DERMAI_BASE_URL", "http://127.0.0.1:8000")
BACKEND_DIR = Path(__file__).resolve().parent

def run_test():
    print(f"[*] Testing DermAI Backend at: {BASE_URL}")
    
    # 1. Health check
    try:
        r_health = requests.get(f"{BASE_URL}/health", timeout=5)
    except requests.exceptions.ConnectionError:
        print(f"[!] ERROR: Could not connect to {BASE_URL}. Ensure uvicorn is running ('uvicorn main:app --reload')")
        sys.exit(1)
        
    print(f"[*] GET /health -> HTTP {r_health.status_code}")
    health_data = r_health.json()
    print(f"    Status: {health_data.get('status')}")
    print(f"    Service: {health_data.get('service')}")
    print(f"    Model Loaded: {health_data.get('model_loaded')}")
    if not health_data.get("model_loaded"):
        print("[!] ERROR: Model is not loaded on backend!")
        sys.exit(1)

    # 2. Authentication (Register/Login test user)
    test_email = "mentor_eval@dermai.test"
    test_password = "SecurePassword2026!"
    
    # Register if not already existing
    r_reg = requests.post(
        f"{BASE_URL}/register",
        json={"email": test_email, "password": test_password},
        timeout=5,
    )
    if r_reg.status_code == 201:
        print(f"[*] POST /register -> HTTP 201 Created (new user registered)")
    elif r_reg.status_code == 409:
        print(f"[*] POST /register -> HTTP 409 Conflict (user already registered)")
    else:
        print(f"[!] Warning on /register: HTTP {r_reg.status_code} - {r_reg.text}")

    # Login
    r_login = requests.post(
        f"{BASE_URL}/login",
        data={"username": test_email, "password": test_password},
        timeout=5,
    )
    print(f"[*] POST /login -> HTTP {r_login.status_code}")
    if r_login.status_code != 200:
        print(f"[!] Login failed: {r_login.text}")
        sys.exit(1)
        
    token = r_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print(f"    Authenticated successfully (Token received)")

    # 3. Choose a test image
    # Prefer a real PAD-UFES-20 image from sample_images if available
    sample_img_path = BACKEND_DIR / "sample_images" / "MEL" / "PAT_680_1289_182.png"
    if not sample_img_path.is_file():
        # Fallback to any file in sample_images
        found = list(BACKEND_DIR.glob("sample_images/*/*.png"))
        if found:
            sample_img_path = found[0]
        else:
            sample_img_path = None

    if sample_img_path and sample_img_path.is_file():
        print(f"[*] Using PAD-UFES-20 sample image: {sample_img_path.name}")
        with open(sample_img_path, "rb") as f:
            img_bytes = f.read()
        file_name = sample_img_path.name
    else:
        print(f"[*] Generating synthetic test image in memory")
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (300, 300), (180, 120, 100)).save(buf, format="PNG")
        img_bytes = buf.getvalue()
        file_name = "test_lesion.png"

    # 4. Upload image
    files = {"file": (file_name, img_bytes, "image/png")}
    r_upload = requests.post(f"{BASE_URL}/upload", headers=headers, files=files, timeout=10)
    print(f"[*] POST /upload -> HTTP {r_upload.status_code}")
    if r_upload.status_code != 201:
        print(f"[!] Upload failed: {r_upload.text}")
        sys.exit(1)
        
    upload_data = r_upload.json()
    case_id = upload_data["case_id"]
    print(f"    Case ID: {case_id}")
    print(f"    Initial Status: {upload_data.get('status')}")
    print(f"    Initial Quality Assessment: {upload_data.get('quality', {}).get('status')}")
    print(f"    Blur Score: {upload_data.get('quality', {}).get('blur_score')}")

    # 5. Assess Image Quality endpoint check
    r_qual = requests.post(f"{BASE_URL}/cases/{case_id}/assess-quality", headers=headers, timeout=5)
    print(f"[*] POST /cases/{case_id}/assess-quality -> HTTP {r_qual.status_code}")
    if r_qual.status_code == 200:
        q = r_qual.json()
        print(f"    Quality Status: {q.get('status')}")
        print(f"    Blur Score: {q.get('blur_score')} | Brightness: {q.get('brightness')}")

    # 6. Run AI Inference / Predict
    r_pred = requests.post(f"{BASE_URL}/cases/{case_id}/predict?force=true", headers=headers, timeout=15)
    print(f"[*] POST /cases/{case_id}/predict -> HTTP {r_pred.status_code}")
    if r_pred.status_code != 200:
        print(f"[!] Prediction failed: {r_pred.text}")
        sys.exit(1)

    pred_data = r_pred.json()
    print(f"    Predicted Class: {pred_data.get('predicted_class')}")
    print(f"    Confidence: {pred_data.get('confidence')}%")
    print(f"    Full Class Probabilities:")
    for cls, prob in pred_data.get("class_probabilities", {}).items():
        print(f"      - {cls}: {prob}%")
    disease = pred_data.get("disease_info", {})
    print(f"    Disease: {disease.get('name')} ({disease.get('common_name')})")
    print(f"    Risk Level: {disease.get('risk_level')}")

    # 7. Verify Case Record in DB
    r_case = requests.get(f"{BASE_URL}/cases/{case_id}", headers=headers, timeout=5)
    print(f"[*] GET /cases/{case_id} -> HTTP {r_case.status_code}")
    case_detail = r_case.json()
    print(f"    Updated Case Status: {case_detail.get('case', {}).get('status')}")
    print(f"    Recorded Predictions Count: {len(case_detail.get('predictions', []))}")
    print(f"[*] Prediction verification completed successfully!")

if __name__ == "__main__":
    run_test()

