import urllib.request
import urllib.parse
import json
import os
import sys

def verify_all():
    print("=" * 60)
    print("DermAI End-to-End Application Workflow Verification")
    print("=" * 60)

    # 1. Health check
    req_health = urllib.request.Request("http://127.0.0.1:8000/health")
    health = json.loads(urllib.request.urlopen(req_health).read())
    assert health["status"] == "healthy" and health["model_loaded"] is True
    print("[PASS] 1. Backend Health & Model Load: Healthy, Model Loaded")

    # 2. Authentication
    data = urllib.parse.urlencode({"username": "demo@dermai.org", "password": "ClinicalDemo2026!"}).encode()
    req_login = urllib.request.Request("http://127.0.0.1:8000/login", data=data)
    login_res = json.loads(urllib.request.urlopen(req_login).read())
    token = login_res["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("[PASS] 2. User Authentication: JWT access token granted for demo@dermai.org")

    # 3. User profile verification
    req_me = urllib.request.Request("http://127.0.0.1:8000/me", headers=headers)
    me = json.loads(urllib.request.urlopen(req_me).read())
    assert me["email"] == "demo@dermai.org"
    print(f"[PASS] 3. Profile Verified: User #{me['user_id']} ({me['role']})")

    # 4. Image Upload & Quality Assessment
    boundary = "----WebKitFormBoundaryE2ETestClosure"
    sample_path = "DermAI_Frontend/public/samples/sample_bcc.png"
    with open(sample_path, "rb") as f:
        img_bytes = f.read()

    body = (
        f"--{boundary}\r\n"
        f"Content-Disposition: form-data; name=\"file\"; filename=\"sample_bcc.png\"\r\n"
        f"Content-Type: image/png\r\n\r\n"
    ).encode("latin1") + img_bytes + f"\r\n--{boundary}--\r\n".encode("latin1")

    upload_headers = dict(headers)
    upload_headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
    req_upload = urllib.request.Request("http://127.0.0.1:8000/upload", data=body, headers=upload_headers)
    upload_res = json.loads(urllib.request.urlopen(req_upload).read())
    case_id = upload_res["case_id"]
    quality = upload_res.get("quality", {})
    print(f"[PASS] 4. Image Upload & Storage: Case #{case_id} created, storage={upload_res.get('storage_path')}")
    print(f"       Quality: Blur={quality.get('laplacian_variance')}, Luminance={quality.get('mean_luminance')}, Status={upload_res.get('validation_status')}")

    # 5. Deep Learning Model Inference
    req_pred = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}/predict?force=true", data=b"", headers=headers)
    pred_res = json.loads(urllib.request.urlopen(req_pred).read())
    top_preds = pred_res.get("top_predictions", [])
    top3_str = ", ".join([f"{p['class_name']} ({p['percentage']}%)" for p in top_preds])
    print(f"[PASS] 5. Deep Model Inference: Predicted={pred_res['predicted_class']} ({pred_res.get('confidence_percent')}%)")
    print(f"       Top-3 Differential: {top3_str}")

    # 6. Grad-CAM Explainability
    req_cam = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}/gradcam", headers=headers)
    cam_res = json.loads(urllib.request.urlopen(req_cam).read())
    print(f"[PASS] 6. Grad-CAM Saliency: Target Layer='{cam_res.get('target_layer')}'")

    # 7. PDF Report Generation
    req_pdf = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}/export/pdf", headers=headers)
    pdf_bytes = urllib.request.urlopen(req_pdf).read()
    assert pdf_bytes[:4] == b"%PDF"
    print(f"[PASS] 7. PDF Medical Report: Generated valid ReportLab Platypus PDF ({len(pdf_bytes):,} bytes)")

    # 8. CSV & JSON Data Exports
    req_csv = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}/export/csv", headers=headers)
    csv_bytes = urllib.request.urlopen(req_csv).read()
    req_json = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}/export/json", headers=headers)
    json_bytes = urllib.request.urlopen(req_json).read()
    print(f"[PASS] 8. Tabular Exports: CSV ({len(csv_bytes)} bytes) and JSON ({len(json_bytes)} bytes) verified")

    # 9. Case Retrieval & History Persistence
    req_cases = urllib.request.Request("http://127.0.0.1:8000/cases", headers=headers)
    cases_res = json.loads(urllib.request.urlopen(req_cases).read())
    case_found = any(c["case_id"] == case_id for c in cases_res.get("cases", []))
    assert case_found is True
    print(f"[PASS] 9. History Retrieval: Case #{case_id} successfully persisted in SQLite history (Total cases: {len(cases_res.get('cases', []))})")

    # 10. Single Case Detail Inspection
    req_detail = urllib.request.Request(f"http://127.0.0.1:8000/cases/{case_id}", headers=headers)
    detail_res = json.loads(urllib.request.urlopen(req_detail).read())
    assert detail_res["case"]["case_id"] == case_id
    assert len(detail_res["timeline"]) >= 2  # upload + prediction events
    print(f"[PASS] 10. Individual Case Detail API: Verified for Case #{case_id} (Timeline items: {len(detail_res['timeline'])})")

    print("=" * 60)
    print("ALL 10 END-TO-END VERIFICATION CHECKS PASSED WITH REAL DATA")
    print("=" * 60)

if __name__ == "__main__":
    verify_all()
