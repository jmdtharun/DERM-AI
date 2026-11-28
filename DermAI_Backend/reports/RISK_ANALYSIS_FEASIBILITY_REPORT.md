# Milestone 3 – Week 6: Risk Analysis & Confidence Reliability Feasibility Report

> **Executive Conclusion:** **Clinical severity, risk-score, and urgency classification are NOT feasible with the current PAD-UFES-20 dataset.** Assigning arbitrary severity levels or risk scores from disease class names or model softmax confidence lacks a clinically validated basis. Instead, DermAI displays the predicted condition, Top-3 differential scores, confidence tier, ambiguity warning (when Top-1/Top-2 margin is small), and an explicit limitation statement.

---

## 1. Dataset Label & Annotation Audit (PAD-UFES-20)

Inspected all `2,298` rows and `26` columns of `E:\infosys\zr7vgbcyr2-1\metadata.csv` using `scripts/run_risk_feasibility_audit.py` (saved in `reports/risk_feasibility_audit.json`):

- **Diagnostic Target (`diagnostic`)**: Contains **only 6 disease class names** (`ACK`, `BCC`, `MEL`, `NEV`, `SCC`, `SEK`).
- **Severity / Staging / Outcome / Urgency Columns**: **None (`0` found)**. There are **no** severity grades (mild/moderate/severe), **no** TNM or Breslow depth staging, **no** longitudinal patient outcomes (metastasis, recurrence, survival), and **no** clinician urgency/triage labels.
- **Auxiliary Clinical Metadata & Missingness**:
  - `biopsed`: Boolean (`True`/`False`) indicating whether histopathology biopsy was performed (`100%` for `BCC`, `SCC`, `MEL`; `24.4%` for `ACK`; `24.6%` for `NEV`; `6.4%` for `SEK`).
  - `diameter_1`, `diameter_2`: Lesion dimensions in millimeters — **missing in `804 / 2,298` rows (`35.0%`)**.
  - Self-reported symptoms (`itch`, `grew`, `hurt`, `changed`, `bleed`, `elevation`) and demographics (`age`, `region`, `fitspatrick`, `gender` — `fitspatrick`/`gender` also missing in `804` rows).

### Why Disease Class Name & Symptoms Cannot Establish Severity

| Class | Count | Biopsied % | Median `diameter_1` | `grew=True` | `bleed=True` | `elevation=True` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **ACK** | 730 | 24.4% | 10.0 mm | 18.4% | 12.2% | 28.2% |
| **BCC** | 845 | 100.0% | 10.0 mm | 50.8% | 54.0% | 85.4% |
| **MEL** | 52 | 100.0% | 13.5 mm | 71.2% | 0.0% | 26.9% |
| **NEV** | 244 | 24.6% | 7.0 mm | 56.1% | 0.8% | 64.8% |
| **SCC** | 192 | 100.0% | 10.0 mm | 40.1% | 31.2% | 78.1% |
| **SEK** | 235 | 6.4% | 8.0 mm | 47.2% | 3.0% | 77.9% |

1. **Intra-class clinical variability**: An early *in-situ* melanoma (`MEL`) vs. a deep nodular ulcerated melanoma, or a superficial basal cell carcinoma (`BCC`) vs. an invasive destructive `BCC`, carry vastly different clinical severities and urgencies—yet both share the exact same class label in PAD-UFES-20.
2. **Symptom overlap**: Benign lesions frequently share "warning" symptoms (`grew=True` in `56.1%` of `NEV` and `47.2%` of `SEK` vs. `40.1%` of `SCC`).
3. **No validated mapping**: PAD-UFES-20 source documentation defines only lesion-type classification, not severity or triage scoring.

---

## 2. Confidence Reliability Evaluation (Held-Out Test Set, `n = 461`)

Evaluated `model/dermai_skin_model.keras` on the patient-separated held-out test set (`reports/confidence_reliability_analysis.png`):

- **Overall Test Accuracy**: `52.93%` (`244` correct, `217` incorrect)
- **Mean Max Confidence**: `0.6105` on correct predictions vs. `0.4896` on incorrect predictions.

### Accuracy by Confidence Tier

| Confidence Tier | Test Images (% of Test) | Empirical Accuracy | Incorrect Predictions |
| :--- | :---: | :---: | :---: |
| **Low (`< 0.40`)** | 92 (19.96%) | **39.13%** | 56 |
| **Moderate (`0.40 – 0.60`)** | 198 (42.95%) | **41.92%** | 115 |
| **High (`0.60 – 0.80`)** | 124 (26.90%) | **68.55%** | 39 |
| **Very High (`>= 0.80`)** | 47 (10.20%) | **85.11%** | 7 |

While higher-confidence predictions are more reliable on average (`85.11%` at `>= 0.80` vs. `39.13%` at `< 0.40`), **softmax confidence is still NOT a clinical safety guarantee**:

### Confidently Incorrect Predictions (`9` cases at confidence `>= 0.75`; `7` at `>= 0.80`)
Examples from `reports/risk_feasibility_audit.json`:
- `PAT_682_1292_978.png`: True **`BCC`** (malignant), predicted **`NEV`** (benign) at **`92.43%`** confidence (runner-up `BCC` at `2.39%`). *Demonstrates that high confidence can still produce dangerous false-benign errors.*
- `PAT_181_281_54.png`: True **`BCC`**, predicted **`SCC`** at **`88.63%`** confidence.
- `PAT_834_1574_276.png`: True **`SCC`**, predicted **`ACK`** at **`84.92%`** confidence.
- `PAT_967_1827_247.png`: True **`BCC`**, predicted **`ACK`** at **`84.51%`** confidence.

### Ambiguous Predictions
- **Top-1 vs. Top-2 margin `< 0.05`**: `48` test cases (`10.4%`), achieving only **`37.50%` accuracy** (e.g., `PAT_369_755_733.png`: True `SCC`, Top-1 `ACK 0.2909` vs. Top-2 `SCC 0.2891`, margin `0.0018`).
- **Top-1 vs. Top-2 margin `< 0.10`**: `91` test cases (`19.7%`), achieving only **`39.56%` accuracy**.
- **Unfamiliar / Poor-Quality Images**: Softmax forces probabilities to sum to `1.0` across the 6 known classes (`ACK, BCC, MEL, NEV, SCC, SEK`) even on out-of-distribution photos, non-lesion skin, or blurry/poorly exposed inputs.

---

## 3. Recommended & Implemented Responsible Application Output

Because severity/urgency classification is unsupported, DermAI (`inference.py`, `main.py`, and `App.jsx`) removes arbitrary risk scores and displays:
1. **Primary Predicted Condition & Experimental Model Score** (`predicted_class`, `confidence_percent`)
2. **Top-3 Ranked Differential Predictions** (`top_predictions`: Rank #1–#3 with class scores)
3. **Confidence Reliability & Ambiguity Indicator** (`prediction_reliability`):
   - `confidence_tier` (`Very High >=80%`, `High 60–80%`, `Moderate 40–60%`, `Low <40%`)
   - `top1_top2_margin_pct` + explicit ambiguity warning whenever `margin < 10%` or `confidence < 50%`
   - `severity_classification_supported: false`
4. **Image Quality Status** (`image_quality.py` pre-screening warnings) & **Grad-CAM Visual Saliency** (`/cases/{case_id}/gradcam`)
5. **Explicit Limitation Statement**: *"Severity, clinical stage, and urgency cannot be determined from PAD-UFES-20 labels or model confidence scores. Output is an experimental educational prediction only—consult a dermatologist for any clinical concern."*

---

## 4. Limitations & Additional Data Requirements for Future Severity Analysis

To support genuine severity or urgency classification in a future milestone, the project would require:
1. **Clinician-Validated Severity / Urgency Ground Truth**: Dermatologist-assigned urgency tiers (e.g., routine vs. 2-week urgent referral) or validated severity scores per image.
2. **Histopathological Staging & Outcomes**: Breslow thickness / Clark level for melanoma, invasion depth/subtype for BCC/SCC, and longitudinal clinical outcomes.
3. **Complete Clinical Metadata & OOD Rejection**: Complete lesion diameter, anatomical site, evolution history (`changed`/`grew`/`bleed`), and out-of-distribution uncertainty detection so unfamiliar inputs are abstained from rather than forced into one of 6 classes.

