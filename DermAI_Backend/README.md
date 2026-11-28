# DermAI - Intelligent Skin Lesion Assessment Platform

DermAI is an end-to-end AI-powered dermatological lesion assessment workspace for academic research and education.

> **Disclaimer:** This project is an experimental prototype created for academic and educational purposes. It is **NOT** a certified medical diagnostic tool or device. Always consult a qualified dermatologist or physician for clinical evaluation.

---

## Architecture Overview

- **Deep Learning & Explainability:** TensorFlow Keras fine-tuned EfficientNetB0 (`dermai_skin_model.keras`) + reusable inference (`inference.py`) with Top-3 differential output, dataset-grounded Risk Classification, and live Grad-CAM saliency (`gradcam.py`), plus Advanced CNN (`EfficientNetV2B0`), Vision Transformer (`ViT-Patch32` / Hybrid Spatial-Token Transformer), HPO, and Weighted Ensemble benchmarks (`scripts/run_advanced_ai_suite.py`).
- **Computer Vision Pipeline:** OpenCV pre-inference quality diagnostics (Laplacian blur variance, mean luminance exposure analysis, dark/bright area fractions).
- **Backend:** FastAPI with JWT authentication (HS256), Argon2id password encryption, live Grad-CAM endpoint (`/cases/{case_id}/gradcam`), and system telemetry (`/analytics/system`).
- **Database:** SQLite relational schema tracking users, cases, uploaded images, registered model versions, and complete prediction history with class probability distributions.
- **Frontend:** React + Vite workspace with User Dashboard, Medical Image Analysis, Prediction Results (Top-3, Risk Triage, Live Grad-CAM), History & Side-by-Side Comparison, Clinician Risk Triage Dashboard, Administrator & AI Telemetry Dashboard, and responsive mobile navigation.

---

## Backend Setup & Run

1. Open PowerShell in `DermAI_Backend`:
```powershell
.\.venv\Scripts\Activate.ps1
```

2. Start the FastAPI development server:
```powershell
uvicorn main:app --reload --port 8000
```

- API Interactive Docs (Swagger): `http://127.0.0.1:8000/docs`
- Health Endpoint: `http://127.0.0.1:8000/health`

---

## Frontend Setup & Run

1. Open PowerShell in `DermAI_Frontend`:
```powershell
npm run dev
```

2. Open the web interface at `http://localhost:5173`.

---

## Automated Testing

To run the complete automated test suite (API integration, upload edge cases, forced storage rollback, image quality checks, reusable inference, and Grad-CAM):
```powershell
pytest tests/
```
All 16 tests pass.

## Analysis, Calibration & Explainability Scripts

- `scripts/run_eda_and_audit.py`: Full PAD-UFES-20 EDA, patient-level splits, quality threshold audit, and localization annotation audit.
- `scripts/evaluate_model_and_calibration.py`: Held-out test evaluation, confusion matrix, and Temperature Scaling calibration + reliability diagram.
- `scripts/run_gradcam_eval.py`: Grad-CAM overlays across 6 class samples (`reports/gradcam/`).
- `scripts/train_compare_mobilenetv3_efficientnetb0.py`: Controlled MobileNetV3-Large vs. EfficientNet-B0 comparison & learning-rate experiment runner.
- `reports/MILESTONE_REPORT.md`: Consolidated milestone deliverables, metrics, and limitations.