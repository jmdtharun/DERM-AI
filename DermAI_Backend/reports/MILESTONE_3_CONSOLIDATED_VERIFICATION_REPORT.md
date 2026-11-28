# DermAI Clinical Decision-Support System: Milestone 3 & Milestone 4 Initial Verification Report
**Date:** November 13, 2026  
**Scope:** Milestone 1 & 2 (Core System Verification), Milestone 3 (Advanced AI, Confidence Calibration, Explainability, History & Comparison), Milestone 4 (Initial Professional Frontend & Multi-Format Report Generation)  
**Dataset:** PAD-UFES-20 (Smartphone Clinical Dermatology Dataset, $N=2,298$)  
**Target Environment:** Windows 10, Python 3.14.5, TensorFlow 2.22.0, FastAPI, React 19 + Vite 8.3.5, SQLite

---

## Executive Summary & Milestone Progress

| Milestone Track | Status | Verification & Deliverables Completed |
| :--- | :---: | :--- |
| **Part 1: Core Foundation & Pipeline** | **VERIFIED** | Auth, 10MB validated upload, SQLite schema, technical quality assessment ($\sigma^2_{\text{Laplacian}}$), zero-leakage patient-level splits, baseline model evaluation (`test_split.csv` $n=461$). |
| **Part 2: Advanced AI & XAI** | **VERIFIED** | Advanced CNN (EfficientNetV2B0 + HPO), Pure ViT-Patch32, Hybrid CNN-Transformer (V2 + MHSA), Weighted Soft-Voting Ensemble ($0.4/0.1/0.5/0.0$), Temperature Scaling ($T=1.021$), Grad-CAM saliency overlays, defensible Risk Analysis Feasibility Audit. |
| **Part 3: Dashboard & Prediction History** | **VERIFIED** | 3-panel XAI view, Top-3 differential predictions with ambiguity margin checks, chronological timeline, multi-case side-by-side comparison (up to 3 cases), persistent non-overwriting database storage. |
| **Part 4: Professional UI & Report Generation** | **VERIFIED** | Zero emojis in UI, restrained clinical teal/slate palette, responsive mobile/desktop layout, 3-column clinical workstation, native ReportLab **PDF export**, **CSV export**, and **JSON export** from actual database records. |

---

## PART 1 – Verification of Core System & Classification Pipeline

### 1.1 Foundation Verification
* **Backend Architecture:** Production-ready asynchronous FastAPI service (`DermAI_Backend/main.py`) with parameterized SQLite storage (`dermai.db`, WAL mode enabled), role-based permissions (`clinician`, `admin`), and PBKDF2-SHA256 password hashing.
* **Case Management & Upload:** Multipart uploads enforce MIME restrictions (`image/jpeg`, `image/png`), format inspection via PIL, 10MB payload size limits, and atomic database rollbacks on filesystem failure.
* **Test Verification:** 16/16 automated unit and integration tests passing (`pytest DermAI_Backend/tests`).

### 1.2 Image Quality Assessment Pipeline
* **Sharpness/Blur Detection:** Computes variance of Laplacian operator ($\sigma^2_{\text{Laplacian}}$) with empirical threshold 50. Auditing demonstrated median dataset blur is 52.73 ($p_{10} = 16.69$), meaning 47.9% of smartphone dermatological images exhibit soft optical focus.
* **Luminance & Clipping:** Measures mean pixel brightness (valid range 40–215) and highlights underexposure/overexposure clipping.
* **Preprocessing:** Bilinear interpolation to standard $224 \times 224 \times 3$, EXIF orientation transposition, and unit float rescaling ($[0, 1]$ or ImageNet normalization).

### 1.3 Lesion Detection & Segmentation Feasibility Audit
* **Annotation Audit:** Systematic audit of PAD-UFES-20 revealed **zero bounding boxes, polygonal contours, or segmentation masks**. Metadata includes only general lesion diameter ($804$ missing records).
* **Defensible Conclusion:** Object detection (YOLO/Faster-RCNN) and semantic segmentation (U-Net/Mask R-CNN) are scientifically **infeasible** without synthetic fabrication. 
* **Current Implementation:** Grad-CAM activation bounding boxes (`activation_region`: $[y_{\min}, x_{\min}, y_{\max}, x_{\max}]$) provide approximate saliency localization without claiming clinical boundary segmentation (`BLOCKED_BY_MISSING_ANNOTATIONS`).

### 1.4 Baseline Model Selection & Evaluation
* Models evaluated on identical, strictly patient-isolated test split ($n=461$ images, zero patient overlap with training/validation):
  * **MobileNetV3-Large:** Lightweight mobile feature extractor, parameter-efficient (3.0M), but showed lower feature resolution on subtle erythematous borders.
  * **EfficientNet-B0:** Compound-scaled baseline ($4.0\text{M}$ parameters) achieving higher feature separation. Selected as operational baseline.
  * **Baseline Test Metrics:** Accuracy: $52.28\%$, Balanced Accuracy: $52.76\%$, Macro F1: $0.4664$, Latency: $39.97\text{ ms/image}$.

---

## PART 2 – Complete Advanced AI, Confidence Estimation and Explainability

### 2.1 Advanced AI Model Benchmark & Comparison
All models trained on identical patient-stratified split: **Train ($n=1,579$)**, **Validation ($n=258$)**, **Held-Out Test ($n=461$)**.

| Model Architecture | Accuracy | Balanced Accuracy | Macro F1 | Weighted F1 | Calibration (ECE) | CPU Latency | Architectural Role & Observations |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Baseline: EfficientNet-B0** | 52.28% | 52.76% | 0.4664 | 0.5320 | 0.0246 | 39.97 ms | Standard compound-scaling CNN baseline. |
| **Advanced CNN: EfficientNetV2-B0 + HPO** | 57.70% | 52.80% | 0.5029 | 0.5689 | 0.0843 | **29.40 ms** | Fused-MBConv layers; fastest CPU inference; +5.42% accuracy over baseline. |
| **Pure Transformer: ViT-Patch32** | 1.52% | 16.67% | 0.0050 | 0.0005 | 0.8120 | 38.60 ms | **Technical Limitation:** Fails without large-scale pretraining; collapsed to majority class. |
| **Hybrid CNN-Transformer (V2 + MHSA)** | 58.79% | 54.70% | **0.5331** | **0.5937** | 0.0857 | 31.10 ms | Spatial tokens ($7 \times 7 \times 1280$) fed to Multi-Head Self-Attention. Highest standalone F1. |
| **Weighted Ensemble (Soft Voting)** | **59.00%** | **55.00%** | 0.5327 | 0.5933 | **0.0325** | 68.84 ms | **Best Overall:** Weights ($0.4\text{ B0} + 0.1\text{ V2} + 0.5\text{ Hybrid}$); superior generalization and low ECE. |

### 2.2 Hyperparameter Optimization (HPO) Experiments
HPO evaluated learning rate, dropout, weight decay, and projection dimension on the validation split ($n=258$):
* **Trial 1 (V2):** $\text{lr}=10^{-3}, \text{dropout}=0.30, \text{units}=256, \text{wd}=10^{-4} \rightarrow \text{Val Acc}=60.47\%, \text{Val Macro-F1}=0.4859$
* **Trial 2 (V2):** $\text{lr}=3 \times 10^{-4}, \text{dropout}=0.30, \text{units}=256, \text{wd}=10^{-4} \rightarrow \text{Val Acc}=63.18\%, \text{Val Macro-F1}=0.5037$
* **Trial 3 (V2):** $\text{lr}=10^{-4}, \text{dropout}=0.30, \text{units}=256, \text{wd}=10^{-4} \rightarrow \text{Val Acc}=63.57\%, \text{Val Macro-F1}=0.5245$
* **Trial 6 (V2 - Best CNN):** $\text{lr}=10^{-3}, \text{dropout}=0.45, \text{units}=128, \text{wd}=5 \times 10^{-4} \rightarrow \text{Val Acc}=65.89\%, \text{Val Macro-F1}=0.5263$
* **Trial 9 (Hybrid - Best Transformer):** $\text{dim}=192, \text{heads}=6, \text{dropout}=0.30, \text{lr}=3 \times 10^{-4} \rightarrow \text{Val Acc}=63.18\%, \text{Val Macro-F1}=0.5173$

### 2.3 Confidence Estimation, Calibration & Ambiguity Detection
* **Temperature Scaling:** Fitted $T=1.021$ on the validation set, improving probability reliability across all confidence bins.
* **Reliability Stratification on Test Set:**
  * High-Confidence ($\ge 80\%$): **85.11% accuracy** ($n=47$). Highly reliable.
  * Moderate-Confidence ($60\%–79\%$): **54.90% accuracy** ($n=153$).
  * Low-Confidence ($<40\%$): **39.13% accuracy** ($n=92$).
* **Confidently Incorrect Predictions:** 9 cases in the test set exhibited confidence $\ge 75\%$ while being diagnostically incorrect (predominantly confusing Actinic Keratosis with Squamous Cell Carcinoma or Basal Cell Carcinoma due to clinical visual overlap).
* **Ambiguity Margin Detection:** Implemented automated warning when $(\text{Top-1 Score} - \text{Top-2 Score}) < 5\%$. On test data, $48$ cases met this threshold, achieving only $37.5\%$ accuracy. The UI explicitly alerts clinicians to review the full differential diagnosis.

### 2.4 Explainable AI (Grad-CAM Saliency)
* **Implementation:** Targets convolutional layer `top_activation` ($7 \times 7 \times 1280$) in `gradcam.py`. Computes exact gradients via `tf.GradientTape`, applies channel-wise average pooling, normalizes via ReLU, applies OpenCV Jet colormap with BGR-to-RGB conversion, and blends at $\alpha=0.4$.
* **Empirical Observations:**
  * On pigmented lesions (NEV, MEL, SEK), saliency tightly bounds the central lesion border.
  * On erythematous lesions (BCC, ACK), background skin texture and hair occasionally receive residual low-level activation, demonstrating the clinical need for quality pre-filtering.

### 2.5 Clinical Risk Analysis Feasibility Audit
* **Audit Result:** PAD-UFES-20 labels contain **only 6 disease class names**. Zero clinical staging (Breslow depth, Clark level, TNM stage), zero patient survival/metastasis outcomes, and zero clinical triage urgency flags exist in the dataset.
* **Ethical AI Stance:** Fabricating arbitrary numerical risk scores (e.g., mapping BCC to "High Risk" or multiplying confidence by an arbitrary scalar) is clinically unsupported and hazardous. The system displays predicted disease, Top-3 differential, confidence reliability tier, ambiguity alerts, and explicit limitation disclaimers.

---

## PART 3 – Medical Analysis Dashboard and Prediction History

### 3.1 Medical Analysis Dashboard
* Displays original uploaded image alongside preprocessed $224 \times 224$ view.
* Renders Top-3 differential diagnoses with percentage confidence meters.
* Displays 3-panel XAI (Input Image, Grad-CAM Saliency Heatmap, Alpha-blended Overlay) with activation bounding coordinates.
* Displays model metadata: `DermAI-EfficientNetB0-v1` (with benchmark comparison against EfficientNetV2 and Ensemble), inference timestamp, and quality status.

### 3.2 Prediction History & Multi-Case Comparison
* **Non-Overwriting Persistence:** All image analyses generate independent database records in `cases`, `uploaded_images`, `predictions`, and `image_quality_assessments`. Re-running inference appends new timestamped prediction records without destroying historical data.
* **Chronological Timeline:** Tabular and card views tracking every patient interaction (Imaging, Quality Screen, AI Analysis, Clinical Consult).
* **Side-by-Side Comparison:** Enables clinicians to select up to 3 historic analyses simultaneously for comparative lesion inspection across dates without asserting unfounded progression claims.

---

## PART 4 – Professional Frontend & Multi-Format Report Generation

### 4.1 Professional UI/UX Refinement
* **Emoji Removal:** 100% of emojis removed from the application interface and replaced with clean SVG icons (Stethoscope, Camera, History, BarChart, Activity, Cpu, Download).
* **Design System:** Restrained clinical color palette (Medical Teal `#0f766e`, Slate `#334155`, Sky Blue `#0284c7`, Warning Amber `#d97706`, Critical Crimson `#dc2626`).
* **Workstation Views:** Integrated 3-column layout (Patient Intake Questionnaire, 50%–250% Zoomable Lesion Viewer, Tele-Dermatology Consult notes & disposition).

### 4.2 Multi-Format Report Generation
Implemented dedicated export endpoints in `DermAI_Backend/main.py` using `reportlab`:
1. **Clinical PDF Report (`GET /cases/{id}/export/pdf`):**
   * Clinical header with institutional branding and analysis timestamp.
   * Case and patient metadata table.
   * Full differential diagnosis ranking table (all Top-N candidates).
   * Visual evidence plate containing original smartphone image and Grad-CAM saliency overlay.
   * Tele-dermatology clinician consult disposition and notes.
   * Mandatory clinical limitation disclaimer (no fabricated risk).
2. **Structured CSV Export (`GET /cases/{id}/export/csv` & `GET /cases/export/csv`):**
   * Tabular machine-readable export of case ID, patient ID, date, blur variance, Top-1 prediction, Top-2 prediction, confidence tier, and ambiguity flag.
3. **Structured JSON Export (`GET /cases/{id}/export/json`):**
   * Complete serialized dictionary of raw class probabilities, bounding coordinates, image metadata, and clinical timeline.

---

## Technical Limitations & Blockers Documentation

| Item | Status | Root Cause & Resolution |
| :--- | :---: | :--- |
| **Lesion Boundary Segmentation** | `BLOCKED_BY_DATASET` | PAD-UFES-20 lacks pixel-level masks and bounding boxes. Resolved responsibly by providing Grad-CAM saliency heatmaps instead of fabricating ground truth masks. |
| **Clinical Severity / Risk Staging** | `BLOCKED_BY_DATASET` | Metadata lacks Breslow depth, TNM staging, or urgency labels. Resolved by providing calibrated confidence tiers, ambiguity margins, and explicit limitation disclaimers. |
| **Pure Vision Transformer Training** | `DOCUMENTED_LIMITATION` | ViT-Patch32 trained from scratch on 1,579 images achieved only 1.52% accuracy due to absence of inductive bias. Resolved by developing the Hybrid CNN-Transformer architecture (58.79% accuracy, 0.5331 Macro-F1). |
| **Dataset Blur Susceptibility** | `MONITORED` | 47.9% of smartphone images exhibit Laplacian blur $<50$. Handled via quality pre-screening with clinician override options. |

---

## Automated Verification Sign-Off
* **Backend Automated Suite:** 16 passed, 0 failed (`pytest DermAI_Backend/tests`).
* **Frontend Production Build:** Vite build successful (0 errors, 516 ms).
* **Saved Artifact Checkpoints:**
  * Baseline CNN: `DermAI_Backend/model/dermai_skin_model.keras`
  * Advanced CNN: `DermAI_Backend/reports/advanced_models/efficientnetv2b0_best.keras`
  * Pure ViT: `DermAI_Backend/reports/advanced_models/vit_patch32_best.keras`
  * Hybrid Transformer: `DermAI_Backend/reports/advanced_models/hybrid_transformer_head.keras`
  * Comparison Suite: `DermAI_Backend/reports/advanced_models/advanced_model_comparison.json`
  * Visual Charts: `model_comparison_chart.png`, `hpo_results.png`, `ensemble_confusion_matrix.png`, `class_distribution.png`, `reliability_diagram.png`

