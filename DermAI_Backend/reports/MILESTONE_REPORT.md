# DermAI — Comprehensive Technical & Milestone Report

> **Disclaimer:** DermAI is an experimental educational prototype trained on PAD-UFES-20 smartphone images. It is **not** a certified medical device or clinical diagnostic tool. Model outputs and Grad-CAM heatmaps must never be used for treatment or clinical decision-making.

---

## 1. System Architecture & End-to-End Flow

```mermaid
flowchart LR
    UI["React + Vite Frontend\n(DermAI_Frontend)"] -->|"JWT Auth + Multipart Image"| API["FastAPI Backend\n(main.py)"]
    API -->|"Validate bytes, format, size"| Store["Disk Storage\n(uploads/)"]
    API -->|"Quality Metrics (OpenCV)"| IQ["image_quality.py"]
    API -->|"Users, Cases, Images, Predictions"| DB[("SQLite\ndermai.db")]
    API -->|"EXIF + RGB + 224x224 Resize"| Inf["Reusable Inference\n(inference.py)"]
    Inf -->|"Forward Pass"| Model["EfficientNetB0 Keras\n(dermai_skin_model.keras)"]
    Inf -->|"Grad-CAM Saliency (Offline/Audit)"| CAM["gradcam.py"]
```

---

## 2. Dataset Inventory, Class Distribution & Patient-Level Splits (PAD-UFES-20)

- **Source**: `E:\infosys\zr7vgbcyr2-1\metadata.csv` and `images/imgs_part_{1,2,3}`
- **Rows & Matching**: `2,298` metadata rows; `2,298 / 2,298` (`100%`) images matched on disk; `0` corrupt/unreadable files.
- **Image Formats & Color Modes**: All `2,298` images are PNG (`858 RGB`, `1,440 RGBA`). Non-default EXIF orientation tags: `0`.
- **Missing Metadata Values**: `804` rows lack clinical questionnaire/measurement fields (`smoke`, `drink`, `pesticide`, `gender`, `skin_cancer_history`, `cancer_history`, `has_piped_water`, `has_sewage_system`, `fitspatrick`, `diameter_1`, `diameter_2`); `background_father` (`818` missing), `background_mother` (`822` missing). Core identifiers (`patient_id`, `lesion_id`, `diagnostic`, `img_id`, `biopsed`) have `0` missing values.

| Class | Full Condition Name | Images | % of Dataset | Unique Patients | Biopsied (%) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **BCC** | Basal Cell Carcinoma | 845 | 36.77% | 513 | 100.0% (845) |
| **ACK** | Actinic Keratosis | 730 | 31.77% | 525 | 24.4% (178) |
| **NEV** | Melanocytic Nevus | 244 | 10.62% | 185 | 24.6% (60) |
| **SEK** | Seborrheic Keratosis | 235 | 10.23% | 176 | 6.4% (15) |
| **SCC** | Squamous Cell Carcinoma | 192 | 8.36% | 133 | 100.0% (192) |
| **MEL** | Melanoma | 52 | 2.26% | 36 | 100.0% (52) |

- **Class Imbalance**: Severe (`16.25:1` ratio between `BCC` and `MEL`). `MEL` represents only `2.26%` of images (`36` patients total).
- **Patient-Level Splitting** (`GroupShuffleSplit`, `SEED=42`, `reports/splits/`):
  - **Train (Fit)**: `1,579` images across `933` patients
  - **Validation**: `258` images across `165` patients
  - **Held-Out Test**: `461` images across `275` patients
  - **Patient Overlap**: `0` across all split pairs (`fit∩val = 0`, `fit∩test = 0`, `val∩test = 0`).
  - **Duplicate Audit**: `15` exact MD5 duplicate pairs exist in PAD-UFES-20, with **`0` cross-split MD5 duplicates**.
- **Generated Artifacts**: `reports/class_distribution.png`, `reports/sample_gallery_6classes.png`, `reports/eda_summary.json`.

---

## 3. Image Quality Measurements & Calibration Audit

Audited all `2,298` PAD-UFES-20 images in `scripts/run_eda_and_audit.py`:
- **Dimensions**: Width `147–3,474` px (median `774`); Height `147–3,476` px (median `774`). `15` images are below `224×224` px.
- **Blur (Laplacian Variance)**: Min `3.48`, P10 `16.69`, Median `52.73`, Mean `129.87`, Max `3,286.34`.
- **Brightness (Mean Grayscale 0–255)**: Min `67.21`, P10 `114.14`, Median `142.15`, P90 `170.94`, Max `219.47`.
- **Contrast (Grayscale Std Dev)**: Min `5.58`, Median `23.97`, Mean `25.24`, Max `64.37`.
- **Provisional Rule Audit (`image_quality.py`)**:
  - `good_quality`: `1,173` (`51.0%`)
  - `poor_quality`: `1,115` (`48.5%`) — driven by `possible_blur` (`1,100` images `< 50.0`), `low_resolution` (`15`), `possible_overexposure` (`3`).
  - `invalid`: `10` (`0.4%`) — raw PNGs exceeding `10 MB`.
- **Calibration Finding**: Because the PAD-UFES-20 median Laplacian variance is `52.73`, the provisional threshold `blur_poor_below = 50` rejects nearly half of real clinical photos. For future tuning against human reference quality labels, moving `blur_poor_below` closer to the 10th percentile (`~16–20`, with `20–50` as `acceptable_quality` warning) would avoid excessive false rejections while still catching flat/severely out-of-focus captures.
- **Generated Artifact**: `reports/image_quality_distributions.png`.

---

## 4. Lesion Localization Annotation Audit

- **Audit Result**: **`BLOCKED_BY_MISSING_ANNOTATIONS`**.
- **Evidence**: Inspected all `26` columns of `metadata.csv` and all subdirectories of `E:\infosys\zr7vgbcyr2-1`. The dataset contains image-level class labels (`diagnostic`) and clinical millimeter diameters (`diameter_1`, `diameter_2`), with **zero bounding-box coordinates** and **zero segmentation masks**.
- **Implemented Alternative**: Grad-CAM spatial saliency (`gradcam.py`) provides exploratory visual attribution for classifier predictions (explicitly labeled as non-segmentation). Supervised lesion boundary detection/segmentation requires mentor approval to integrate an externally annotated dataset (e.g., ISIC 2018 Task 1 or HAM10000 masks).

---

## 5. Training Setup Audit & Controlled Experiment Plan

### 5.1 Current Model Configuration (Verified from `model/DermAI_Train_Model_Fixed.ipynb`)

| Parameter | Current Value |
| :--- | :--- |
| Model Version & Checkpoint | `DermAI-EfficientNetB0-v1` (`model/dermai_skin_model.keras`) |
| Architecture | ImageNet-pretrained `EfficientNetB0` + `GlobalAveragePooling2D` + `Dropout(0.30)` + `Dense(6, softmax)` |
| Preprocessing | EXIF transpose, RGB, resize `224×224` (Bilinear), float32 `[0, 255]` (internal EfficientNet rescaling) |
| Augmentation (Train only) | `RandomFlip('horizontal')`, `RandomRotation(0.05)` |
| Loss & Class Weighting | `sparse_categorical_crossentropy` + `compute_class_weight('balanced')` |
| Optimizer & Learning Rates | Stage 1 (Head, 8 epochs): `Adam(lr=1e-3)`, backbone frozen; Stage 2 (Fine-tune, 5 epochs): `Adam(lr=1e-5)`, last 30 non-BN layers unfrozen |
| Batch Size & Seed | `batch_size = 32`, `SEED = 42` |
| Callbacks | `ModelCheckpoint(val_loss)`, `EarlyStopping(patience=3)`, `ReduceLROnPlateau(factor=0.3, patience=2)` |
| Epoch-by-Epoch Training Logs | **Not recorded locally** (`training_history.csv` from Google Colab was not exported to `model/`) |

### 5.2 Controlled Learning-Rate & Architecture Experiment Plan

Implemented in `scripts/train_compare_mobilenetv3_efficientnetb0.py` (preserving the existing production checkpoint by outputting exclusively to `reports/experiments/`):

| Experiment ID | Architecture | Stage / Trainable Layers | Candidate LR | Split & Seed | Batch / Optimizer | Metrics Recorded |
| :--- | :--- | :--- | :---: | :--- | :--- | :--- |
| `EXP-LR-1` | `EfficientNetB0` | Fine-tune last 30 non-BN layers | `1e-3` | `fit/val/test`, Seed 42 | `32` / `Adam` | Val/Test Loss, Acc, Bal Acc, Macro F1 |
| `EXP-LR-2` | `EfficientNetB0` | Fine-tune last 30 non-BN layers | `1e-4` | `fit/val/test`, Seed 42 | `32` / `Adam` | Val/Test Loss, Acc, Bal Acc, Macro F1 |
| `EXP-LR-3` | `EfficientNetB0` | Fine-tune last 30 non-BN layers | `1e-5` | `fit/val/test`, Seed 42 | `32` / `Adam` | Val/Test Loss, Acc, Bal Acc, Macro F1 |
| `EXP-ARCH-MN` | `MobileNetV3Large` | Head (`1e-3`) + Fine-tune (`1e-5`) | `1e-3` / `1e-5` | `fit/val/test`, Seed 42 | `32` / `Adam` | Acc, Bal Acc, Macro F1, CM, ms/img |

- **Why test these LRs?** `1e-3` tests whether fast adaptation causes gradient instability/catastrophic forgetting in unfrozen backbone weights; `1e-4` tests moderate step size for faster convergence; `1e-5` provides conservative fine-tuning preserving ImageNet filters.

---

## 6. Held-Out Test Evaluation & Confidence Calibration

Evaluated `model/dermai_skin_model.keras` on the patient-separated splits (`val = 258`, `test = 461`) via `scripts/evaluate_model_and_calibration.py`:

- **Held-Out Test Metrics ($n = 461$)**:
  - **Accuracy**: `51.84%` (`0.5184`)
  - **Balanced Accuracy**: `52.32%` (`0.5232`)
  - **Macro F1**: `0.4618` | **Weighted F1**: `0.5294`
  - **CPU Inference Latency**: `45.45 ms/image` (batch evaluation)
- **Per-Class Test Breakdown**:
  - `ACK` ($n=127$): Precision `0.621`, Recall `0.646`, F1 `0.633`
  - `BCC` ($n=174$): Precision `0.688`, Recall `0.443`, F1 `0.538`
  - `MEL` ($n=7$): Precision `0.182`, Recall `0.571`, F1 `0.276`
  - `NEV` ($n=49$): Precision `0.542`, Recall `0.653`, F1 `0.593`
  - `SCC` ($n=49$): Precision `0.171`, Recall `0.245`, F1 `0.202`
  - `SEK` ($n=55$): Precision `0.485`, Recall `0.582`, F1 `0.529`
- **Principal Errors**: Strong bidirectional confusion between `BCC` and `SCC` (`39` true BCCs predicted as SCC; `21` true SCCs predicted as BCC) and `BCC`/`ACK` (`29` true BCCs predicted as ACK). Low `MEL` precision (`0.182`) reflects severe class scarcity (`35` training images, `7` test images).
- **Calibration (Temperature Scaling fitted on Validation Split ONLY)**:
  - Optimal Temperature: $T = 1.021$
  - **Test ECE**: `0.0611` (uncalibrated) $\rightarrow$ `0.0553` (calibrated)
  - **Test Brier Score**: `0.5946` $\rightarrow$ `0.5945`
  - **Test NLL**: `1.1667` $\rightarrow$ `1.1670`
  - **Limitation**: In mid-confidence bins (`0.4–0.6`), observed accuracy (`39.3%–45.5%`) is lower than mean softmax confidence (`44.8%–54.6%`). Softmax scores represent experimental model confidence, not calibrated clinical probabilities.
- **Generated Artifacts**: `reports/confusion_matrix.png`, `reports/reliability_diagram.png`, `reports/evaluation_and_calibration.json`.

---

## 7. Grad-CAM Explainability Evaluation (6 Real Dataset Images)

Evaluated via `gradcam.py` and `scripts/run_gradcam_eval.py` using pre-softmax logits with target layer **`efficientnetb0/top_activation` (`7×7×1280` final convolutional feature map)** and explicit BGR-to-RGB conversion:

| True Class | Image | Original Mode / Size | Predicted Class (Score) | Top-3 Output | Visual Observation (`gradcam_summary_grid.png`) |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **ACK** | `PAT_1545_1867_547.png` | RGB `640×640` | `ACK` (60.38%) | ACK 60.4%, SCC 16.4%, BCC 15.4% | Activates along erythematous scaly lesion border and surgical pen markings. |
| **BCC** | `PAT_46_881_939.png` | RGBA `1325×1325` | `ACK` (45.61%) *(Miss)* | ACK 45.6%, SCC 27.9%, BCC 23.9% | Focuses on surrounding skin rather than central hypopigmented patch, explaining misclassification. |
| **MEL** | `PAT_680_1289_182.png` | RGBA `1018×1018` | `MEL` (92.89%) | MEL 92.9%, NEV 2.6%, BCC 1.7% | Tight, well-centered hotspot directly on the pigmented lesion. |
| **NEV** | `PAT_1453_1567_250.png` | RGB `334×334` | `NEV` (33.92%) | NEV 33.9%, SEK 24.3%, ACK 22.0% | Diffuse activation toward lower-right background skin; low model confidence. |
| **SCC** | `PAT_183_283_495.png` | RGBA `270×270` | `SCC` (42.22%) | SCC 42.2%, ACK 22.3%, BCC 18.6% | Split attention between central nodule and upper sun-damaged skin background. |
| **SEK** | `PAT_1549_1882_230.png` | RGB `774×774` | `SEK` (71.32%) | SEK 71.3%, NEV 11.4%, MEL 8.2% | Strong focus on central lesion despite dense hair occlusion; minor corner edge activation. |

- **Limitations**: `7×7` spatial resolution at `top_activation` produces coarse heatmaps after upsampling to `224×224`; background skin/hair/markings can trigger activations; Grad-CAM does not prove clinical validity or provide lesion segmentation.
- **Generated Artifacts**: `reports/gradcam/gradcam_summary_grid.png`, individual per-class overlays, `reports/gradcam/gradcam_results.json`.

---

## 8. Model Packaging, Reusable Inference & Backend Integration

- **Organized Artifact**: `model/model_config.json`, `model/labels.json`, `model/dermai_skin_model.keras`.
- **Reusable Inference Module**: `inference.py` (`load_model_artifact`, `preprocess_image`, `get_top_predictions`, `predict_image`, `predict_image_safe`).
- **FastAPI Integration**: `/cases/{case_id}/predict` in `main.py` delegates to `inference.py` and returns `inference_status`, `model_version`, `predicted_at`, `predicted_class`, `confidence`, `confidence_percent`, `top_predictions` (Top-3), `class_probabilities`, `disease_info`, `image_quality`, and `disclaimer`.
- **Security & Setup**: `.env` is excluded in `.gitignore` (`line 2`), secrets are loaded via `python-dotenv`, ownership checks enforce HTTP 404 on unauthorized cases, and `API_CONTRACT.md` documents all endpoints and status codes (`400`, `401`, `404`, `409`, `413`, `415`, `422`).

