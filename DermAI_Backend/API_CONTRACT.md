# DermAI API Contract (v2.0 - Fully Implemented)

Educational AI skin lesion assessment platform. Output is NOT a medical diagnosis. The API validates images, checks technical quality, runs deep learning model inference (EfficientNetB0), stores case history, and serves interactive frontend telemetry.

- Base URL (local): http://127.0.0.1:8000
- Interactive docs: http://127.0.0.1:8000/docs
- Frontend URL (local): http://localhost:5173

## Conventions
- Errors use the format `{"detail": "message"}` or `{"detail": {"error": "...", "quality": {...}}}`.
- Protected endpoints need the header `Authorization: Bearer <token>`.
- Tokens are JWT (HS256) and expire after 30 minutes.
- Passwords are encrypted with Argon2id.

## Endpoints

### GET /health
- Auth: none
- Returns health status, service name, version, and model load status.
- Success: `200 OK`

### GET /conditions
- Auth: none
- Returns clinical descriptions, severity risk levels, symptoms, and medical recommendations for all 6 classified skin conditions (ACK, BCC, MEL, NEV, SCC, SEK).
- Success: `200 OK`

### POST /register
- Auth: none
- Request body: JSON `{"email": "user@example.com", "password": "minimum12chars"}`
- Success: `201 Created`
- Errors:
  - `400` `{"detail":"Password must be at least 12 characters"}`
  - `409` `{"detail":"Email already registered"}`

 ## POST /login
- Auth: none
- Request: form fields `username` (email) and `password`
- Success: `200 OK`, returns `access_token`, `token_type`, `expires_in`
- Errors:
  - `401` `{"detail":"Incorrect email or password"}`

### GET /me
- Auth: required
- Success: `200 OK`
```json
{"user_id": 1, "email": "user@example.com", "role": "user"}
```

### POST /upload
- Auth: required
- Request: `multipart/form-data` with one file field named `file`
- Validations: JPEG or PNG only, maximum 10 MB, decodable image pixels
- Metadata stored: original filename, mime type, file size, storage path
- Success: `201 Created`
```json
{
  "case_id": 4,
  "status": "uploaded",
  "image_format": "PNG",
  "message": "Image validated and saved",
  "storage_path": "uploads/...",
  "image_url": "/uploads/...",
  "quality": { "status": "good_quality", "blur_score": 72.5, "brightness": 152.4 }
}
```
- Errors:
  - `400` `{"detail": "Empty file"}` or `{"detail": "Invalid or corrupted image"}`
  - `413` `{"detail": "File exceeds 10 MB"}`
  - `415` `{"detail": "Only JPEG and PNG images are supported"}`

### GET /cases
- Auth: required
- Lists all cases belonging to the authenticated user, ordered by creation date descending.
- Includes latest image metadata and latest AI prediction details (with class probabilities and disease info).
- Success: `200 OK`

### GET /cases/{case_id}
- Auth: required
- Path parameter: `case_id` (integer)
- Returns complete case records, all uploaded image iterations, and full prediction history.
- Success: `200 OK`

### GET /cases/{case_id}/image
- Auth: required
- Serves the stored image file with appropriate media type (`image/png` or `image/jpeg`).

### POST /cases/{case_id}/assess-quality
- Auth: required
- Executes non-destructive technical image quality checks (Laplacian variance blur detection, mean luminance, dark and bright pixel ratios).
- Success: `200 OK`

### POST /cases/{case_id}/predict
- Auth: required
- Query parameter: `force` (boolean, default false) - overrides low quality warning if true
- Pipeline: EXIF transposition, RGB conversion, bilinear 224x224 resize, EfficientNetB0 forward inference via `inference.py`, Top-3 ranking, prediction persistence in `prediction_history`, case status update to `predicted`.
- Success: `200 OK`
```json
{
  "case_id": 4,
  "inference_status": "success",
  "model_version": "DermAI-EfficientNetB0-v1",
  "predicted_at": "2026-11-10T13:45:00+00:00",
  "predicted_class": "MEL",
  "confidence": 94.25,
  "confidence_percent": 94.25,
  "top_predictions": [
    { "rank": 1, "class_name": "MEL", "score": 0.9425, "percentage": 94.25 },
    { "rank": 2, "class_name": "BCC", "score": 0.021, "percentage": 2.1 },
    { "rank": 3, "class_name": "NEV", "score": 0.018, "percentage": 1.8 }
  ],
  "class_probabilities": {
    "ACK": 1.2,
    "BCC": 2.1,
    "MEL": 94.25,
    "NEV": 1.8,
    "SCC": 0.4,
    "SEK": 0.25
  },
  "prediction_reliability": {
    "severity_classification_supported": false,
    "severity_status": "Not supported — PAD-UFES-20 provides lesion class names only (no severity grades, staging, or outcomes).",
    "confidence_tier": "Very High (>=80%)",
    "top1_top2_margin_pct": 92.15,
    "is_ambiguous": false,
    "ambiguity_notice": null,
    "limitation_statement": "Severity, clinical stage, and urgency cannot be determined from PAD-UFES-20 labels or model confidence scores. Output is an experimental educational prediction only."
  },
  "disease_info": {
    "code": "MEL",
    "name": "Melanoma",
    "common_name": "Malignant Melanoma",
    "risk_level": "Critical",
    "recommendation": "URGENT consultation with a dermatologist..."
  },
  "image_quality": { "status": "good_quality", "blur_score": 72.5 },
  "disclaimer": "Experimental educational prediction only; not a medical diagnosis."
}
```
- Errors:
  - `401` Missing or invalid JWT token
  - `404` Case not found (or owned by a different user)
  - `422` `{"detail": {"error": "image_quality_too_low", "quality": {...}}}` when `force=false` and quality is `poor_quality`/`invalid`

### GET /cases/{case_id}/gradcam
- Auth: required (strict case ownership enforced)
- Computes live Grad-CAM saliency heatmap and overlay (`efficientnetb0/top_activation`) for the case's stored image.
- Success: `200 OK`, returns `case_id`, `model_version`, `target_layer`, `predicted_class`, `confidence_percent`, `is_blank_cam`, `overlay_base64`, `heatmap_base64`, and `disclaimer`.
- Errors: `401`, `404`.

### GET /analytics/system
- Auth: required
- Returns aggregate non-PII database telemetry (`total_users`, `total_cases`, `predicted_cases`, `pending_cases`, `total_predictions`, `prediction_class_counts`, `registered_models`) plus benchmark/calibration/advanced-model reports from `reports/`.
- Success: `200 OK`

## Database Tables
- `users`: user accounts and Argon2 hashes
- `cases`: patient cases linked to users
- `uploaded_images`: storage paths, validation status, original filenames, mime types, and file sizes
- `model_versions`: registered model files (e.g. `DermAI-EfficientNetB0-v1`)
- `prediction_history`: prediction records, predicted class, confidence, JSON class probabilities, and timestamps

## Automated Test Suite
- Automated test coverage in `tests/test_api.py`, `tests/test_image_quality.py`, and `tests/test_inference_gradcam.py`.
- Run tests via `python -m pytest tests/ -v`. All 16 tests pass.