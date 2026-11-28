import io
import sys
from pathlib import Path
import pytest
from PIL import Image
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import app, initialize_db

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    initialize_db()


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "DermAI API"


def test_conditions_metadata():
    response = client.get("/conditions")
    assert response.status_code == 200
    data = response.json()
    assert "ACK" in data
    assert "BCC" in data
    assert "MEL" in data
    assert "NEV" in data
    assert "SCC" in data
    assert "SEK" in data
    assert data["MEL"]["risk_level"] == "Critical"


def test_register_and_login():
    import uuid
    unique_email = f"test_{uuid.uuid4().hex[:8]}@example.com"
    short_pw = "short"
    valid_pw = "SuperSecurePassword123!"

    # Test short password rejection
    res_short = client.post("/register", json={"email": unique_email, "password": short_pw})
    assert res_short.status_code == 400
    assert "12 characters" in res_short.json()["detail"]

    # Test successful registration
    res_reg = client.post("/register", json={"email": unique_email, "password": valid_pw})
    assert res_reg.status_code == 201
    assert res_reg.json()["email"] == unique_email

    # Test duplicate registration
    res_dup = client.post("/register", json={"email": unique_email, "password": valid_pw})
    assert res_dup.status_code == 409

    # Test login wrong password
    res_bad_login = client.post("/login", data={"username": unique_email, "password": "wrongpassword123!"})
    assert res_bad_login.status_code == 401

    # Test login success
    res_login = client.post("/login", data={"username": unique_email, "password": valid_pw})
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    assert token

    # Test /me
    headers = {"Authorization": f"Bearer {token}"}
    res_me = client.get("/me", headers=headers)
    assert res_me.status_code == 200
    assert res_me.json()["email"] == unique_email


def test_upload_and_predict_flow():
    import uuid
    email = f"user_{uuid.uuid4().hex[:8]}@example.com"
    password = "SafePassword999!"

    client.post("/register", json={"email": email, "password": password})
    token = client.post("/login", data={"username": email, "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Create a 250x250 RGB test image
    buf = io.BytesIO()
    img = Image.new("RGB", (250, 250), color=(180, 120, 100))
    img.save(buf, format="PNG")
    buf.seek(0)

    # Upload
    upload_res = client.post(
        "/upload",
        headers=headers,
        files={"file": ("lesion_test.png", buf, "image/png")},
    )
    assert upload_res.status_code == 201
    case_id = upload_res.json()["case_id"]
    assert case_id > 0
    assert upload_res.json()["status"] == "uploaded"

    # Assess quality
    quality_res = client.post(f"/cases/{case_id}/assess-quality", headers=headers)
    assert quality_res.status_code == 200
    q_data = quality_res.json()
    assert "blur_score" in q_data
    assert "brightness" in q_data

    # List cases
    cases_res = client.get("/cases", headers=headers)
    assert cases_res.status_code == 200
    cases_list = cases_res.json()["cases"]
    assert any(c["case_id"] == case_id for c in cases_list)

    # Predict with force=True (since a solid color image is flagged as blurry by cv2 Laplacian)
    pred_res = client.post(f"/cases/{case_id}/predict?force=true", headers=headers)
    assert pred_res.status_code == 200
    p_data = pred_res.json()
    assert p_data["inference_status"] == "success"
    assert p_data["model_version"] == "DermAI-EfficientNetB0-v1"
    assert p_data["predicted_at"]
    assert "predicted_class" in p_data
    assert "confidence" in p_data
    assert p_data["confidence_percent"] == p_data["confidence"]
    assert len(p_data["top_predictions"]) == 3
    assert p_data["top_predictions"][0]["class_name"] == p_data["predicted_class"]
    assert "prediction_reliability" in p_data
    assert p_data["prediction_reliability"]["severity_classification_supported"] is False
    assert p_data["prediction_reliability"]["confidence_tier"]
    assert "class_probabilities" in p_data
    assert "disease_info" in p_data
    assert p_data["disease_info"]["name"]

    # Verify live Grad-CAM endpoint (with original_base64 & activation_region)
    gcam_res = client.get(f"/cases/{case_id}/gradcam", headers=headers)
    assert gcam_res.status_code == 200
    g_data = gcam_res.json()
    assert g_data["original_base64"]
    assert g_data["overlay_base64"]
    assert g_data["heatmap_base64"]
    assert g_data["activation_region"]["peak_x_pct"] >= 0
    assert g_data["target_layer"]

    # Verify intake questionnaire & Tele-Derm consult persistence
    intake_res = client.put(
        f"/cases/{case_id}/intake",
        headers=headers,
        json={"reason_for_visit": "Changing spot", "skin_type": "Type II", "anatomical_region": "Back", "symptoms": {"grew": True}},
    )
    assert intake_res.status_code == 200

    consult_res = client.post(
        f"/cases/{case_id}/consult",
        headers=headers,
        json={"clinical_impression": "Needs exam", "recommendation": "Physical Exam", "follow_up_interval": "3 months", "notes": "Schedule dermoscopy"},
    )
    assert consult_res.status_code == 201

    # Verify system analytics endpoint
    assert client.get("/analytics/system").status_code == 401
    ana_res = client.get("/analytics/system", headers=headers)
    assert ana_res.status_code == 200
    assert "database_telemetry" in ana_res.json()

    # Verify GET /cases/{case_id} now has prediction details
    case_detail_res = client.get(f"/cases/{case_id}", headers=headers)
    assert case_detail_res.status_code == 200
    detail_data = case_detail_res.json()
    assert detail_data["case"]["status"] == "predicted"
    assert len(detail_data["predictions"]) >= 1
    assert detail_data["latest_prediction"]["predicted_class"] == p_data["predicted_class"]
    assert detail_data["latest_prediction"]["prediction_reliability"]["severity_classification_supported"] is False


def test_upload_edge_cases_and_case_security():
    import uuid
    pw = "SafePassword999!"
    email_a = f"edge_a_{uuid.uuid4().hex[:8]}@example.com"
    email_b = f"edge_b_{uuid.uuid4().hex[:8]}@example.com"

    client.post("/register", json={"email": email_a, "password": pw})
    client.post("/register", json={"email": email_b, "password": pw})
    token_a = client.post("/login", data={"username": email_a, "password": pw}).json()["access_token"]
    token_b = client.post("/login", data={"username": email_b, "password": pw}).json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Unauthenticated request -> 401
    assert client.get("/cases").status_code == 401

    # 1. Zero-byte empty file -> 400
    res_empty = client.post("/upload", headers=headers_a, files={"file": ("empty.png", b"", "image/png")})
    assert res_empty.status_code == 400

    # 2. Non-image text file -> 400
    res_txt = client.post("/upload", headers=headers_a, files={"file": ("note.txt", b"not an image", "text/plain")})
    assert res_txt.status_code == 400

    # 3. Unsupported image format (GIF) -> 415
    gif_buf = io.BytesIO()
    Image.new("RGB", (250, 250), (100, 100, 100)).save(gif_buf, format="GIF")
    gif_buf.seek(0)
    res_gif = client.post("/upload", headers=headers_a, files={"file": ("anim.gif", gif_buf, "image/gif")})
    assert res_gif.status_code == 415

    # 4. Oversized (>10 MB) upload -> 413
    oversized = b"0" * (10 * 1024 * 1024 + 10)
    res_big = client.post("/upload", headers=headers_a, files={"file": ("huge.png", oversized, "image/png")})
    assert res_big.status_code == 413

    # 5. Tiny image (32x32) -> uploaded with quality warning, blocked on /predict without force=true (422)
    tiny_buf = io.BytesIO()
    Image.new("RGB", (32, 32), (180, 120, 100)).save(tiny_buf, format="PNG")
    tiny_buf.seek(0)
    res_tiny = client.post("/upload", headers=headers_a, files={"file": ("tiny.png", tiny_buf, "image/png")})
    assert res_tiny.status_code == 201
    tiny_case_id = res_tiny.json()["case_id"]
    assert res_tiny.json()["quality"]["status"] == "poor_quality"
    assert "low_resolution" in res_tiny.json()["quality"]["issues"]

    res_pred_blocked = client.post(f"/cases/{tiny_case_id}/predict", headers=headers_a)
    assert res_pred_blocked.status_code == 422

    # 6. Cross-user case access -> 404
    assert client.get(f"/cases/{tiny_case_id}", headers=headers_b).status_code == 404
    assert client.get(f"/cases/{tiny_case_id}/gradcam", headers=headers_b).status_code == 404
    assert client.get("/cases/999999", headers=headers_a).status_code == 404


def test_forced_storage_failure_rolls_back(monkeypatch):
    import uuid
    import main as main_mod

    email = f"fail_{uuid.uuid4().hex[:8]}@example.com"
    pw = "SafePassword999!"
    client.post("/register", json={"email": email, "password": pw})
    token = client.post("/login", data={"username": email, "password": pw}).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    before_count = len(client.get("/cases", headers=headers).json()["cases"])

    def fail_replace(*args, **kwargs):
        raise OSError("Simulated disk failure")

    monkeypatch.setattr(main_mod.os, "replace", fail_replace)

    buf = io.BytesIO()
    Image.new("RGB", (250, 250), (150, 150, 150)).save(buf, format="PNG")
    buf.seek(0)
    res = client.post("/upload", headers=headers, files={"file": ("fail.png", buf, "image/png")})
    assert res.status_code == 500

    # Verify SQLite context rolled back the case insert so no orphan DB row exists
    after_count = len(client.get("/cases", headers=headers).json()["cases"])
    assert after_count == before_count
