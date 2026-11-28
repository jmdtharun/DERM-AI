"""
Milestone 3 - Week 6: Risk Analysis & Confidence Reliability Audit
Examines PAD-UFES-20 labels/annotations for severity/staging/urgency feasibility,
and evaluates model confidence vs empirical accuracy, confidently incorrect cases,
and ambiguous predictions on the patient-separated held-out test set (n=461).
"""

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from inference import load_model_artifact, preprocess_image

DATASET_META = Path("E:/infosys/zr7vgbcyr2-1/metadata.csv")
TEST_SPLIT = BACKEND_DIR / "reports" / "splits" / "test_split.csv"
REPORTS_DIR = BACKEND_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def audit_dataset_labels() -> dict:
    df = pd.read_csv(DATASET_META)
    cols = df.columns.tolist()

    severity_cols = [c for c in cols if any(k in c.lower() for k in ("sever", "stage", "grade", "urgen", "outcome", "breslow", "clark", "tnm", "risk"))]
    clinical_symptom_cols = ["itch", "grew", "hurt", "changed", "bleed", "elevation"]

    per_class_clinical = {}
    for cls_name, sub in df.groupby("diagnostic"):
        sym_stats = {}
        for sc in clinical_symptom_cols:
            true_cnt = int((sub[sc].astype(str).str.upper() == "TRUE").sum())
            sym_stats[sc] = round(true_cnt / len(sub) * 100.0, 1)
        diam_valid = sub["diameter_1"].dropna()
        per_class_clinical[cls_name] = {
            "count": int(len(sub)),
            "biopsed_pct": round(float(sub["biopsed"].mean()) * 100.0, 1),
            "diameter_1_median_mm": round(float(diam_valid.median()), 2) if len(diam_valid) else None,
            "symptom_true_pct": sym_stats,
        }

    return {
        "total_rows": int(len(df)),
        "all_columns": cols,
        "severity_stage_outcome_urgency_columns_found": severity_cols,
        "has_severity_grades": False,
        "has_disease_stages": False,
        "has_clinical_outcomes": False,
        "has_urgency_labels": False,
        "available_clinical_annotations": {
            "diagnostic": "6 lesion class names (ACK, BCC, MEL, NEV, SCC, SEK)",
            "biopsed": "Boolean whether histopathology biopsy was performed",
            "diameter_1_diameter_2": "Lesion size in mm (missing in 804/2298 rows)",
            "symptoms": "Self-reported itch, grew, hurt, changed, bleed, elevation (True/False/UNK)",
            "demographics_and_site": "age, region, fitspatrick (804 missing), gender (804 missing)",
        },
        "per_class_clinical_summary": per_class_clinical,
    }


def evaluate_confidence_reliability() -> dict:
    test_df = pd.read_csv(TEST_SPLIT)
    model, class_labels, _ = load_model_artifact()
    class_names = [class_labels[str(i)] for i in range(len(class_labels))]
    class_to_id = {c: i for i, c in enumerate(class_names)}

    images = []
    for _, row in test_df.iterrows():
        arr, _ = preprocess_image(row["image_path"])
        images.append(arr)
    batch = np.stack(images, axis=0)
    probs = model.predict(batch, batch_size=32, verbose=0)

    y_true = test_df["diagnostic"].astype(str).map(class_to_id).values
    y_pred = probs.argmax(axis=1)
    max_conf = probs.max(axis=1)
    sorted_probs = np.sort(probs, axis=1)[:, ::-1]
    margins = sorted_probs[:, 0] - sorted_probs[:, 1]
    correct = (y_pred == y_true)

    # Confidence tiers
    tiers = [
        ("Low (<0.40)", max_conf < 0.40),
        ("Moderate (0.40-0.60)", (max_conf >= 0.40) & (max_conf < 0.60)),
        ("High (0.60-0.80)", (max_conf >= 0.60) & (max_conf < 0.80)),
        ("Very High (>=0.80)", max_conf >= 0.80),
    ]
    tier_stats = []
    for label, mask in tiers:
        cnt = int(mask.sum())
        acc = float(correct[mask].mean()) if cnt > 0 else None
        tier_stats.append({
            "tier": label,
            "count": cnt,
            "pct_of_test": round(cnt / len(test_df) * 100.0, 2),
            "empirical_accuracy": round(acc, 4) if acc is not None else None,
            "incorrect_count": int((~correct & mask).sum()),
        })

    # Confidently incorrect predictions (confidence >= 0.75 and wrong)
    conf_wrong_idx = np.where((max_conf >= 0.75) & (~correct))[0]
    conf_wrong_idx = conf_wrong_idx[np.argsort(max_conf[conf_wrong_idx])[::-1]]
    confidently_incorrect = []
    for i in conf_wrong_idx[:10]:
        top2_idx = np.argsort(probs[i])[::-1][:2]
        confidently_incorrect.append({
            "img_id": str(test_df.iloc[i]["img_id"]),
            "true_class": class_names[int(y_true[i])],
            "predicted_class": class_names[int(y_pred[i])],
            "confidence": round(float(max_conf[i]), 4),
            "runner_up": f"{class_names[int(top2_idx[1])]} ({probs[i][top2_idx[1]]:.4f})",
        })

    # Ambiguous predictions (Top-1 - Top-2 margin < 0.05)
    ambig_mask = margins < 0.05
    ambig_idx = np.where(ambig_mask)[0]
    ambig_idx = ambig_idx[np.argsort(margins[ambig_idx])]
    ambiguous_examples = []
    for i in ambig_idx[:10]:
        top2_idx = np.argsort(probs[i])[::-1][:2]
        ambiguous_examples.append({
            "img_id": str(test_df.iloc[i]["img_id"]),
            "true_class": class_names[int(y_true[i])],
            "top_1": f"{class_names[int(top2_idx[0])]} ({probs[i][top2_idx[0]]:.4f})",
            "top_2": f"{class_names[int(top2_idx[1])]} ({probs[i][top2_idx[1]]:.4f})",
            "margin": round(float(margins[i]), 4),
            "was_correct": bool(correct[i]),
        })

    # Plot Confidence Tier Accuracy + Correct vs Incorrect Confidence Distributions
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    t_names = [t["tier"] for t in tier_stats]
    t_accs = [(t["empirical_accuracy"] or 0) * 100 for t in tier_stats]
    t_cnts = [t["count"] for t in tier_stats]
    bars = axes[0].bar(t_names, t_accs, color=["#94a3b8", "#f59e0b", "#0284c7", "#0f766e"])
    for bar, cnt, acc_v in zip(bars, t_cnts, t_accs):
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5, f"{acc_v:.1f}%\n(n={cnt})", ha="center", va="bottom", fontsize=8.5)
    axes[0].set_ylim(0, 105)
    axes[0].set_ylabel("Empirical Accuracy (%)")
    axes[0].set_title("Empirical Accuracy by Model Confidence Tier (Test n=461)")
    axes[0].tick_params(axis="x", rotation=12)

    axes[1].hist(max_conf[correct], bins=20, alpha=0.65, label=f"Correct (n={int(correct.sum())})", color="#0f766e")
    axes[1].hist(max_conf[~correct], bins=20, alpha=0.65, label=f"Incorrect (n={int((~correct).sum())})", color="#dc2626")
    axes[1].axvline(0.75, color="black", linestyle="--", label="Confidently Wrong Cutoff (0.75)")
    axes[1].set_xlabel("Max Softmax Confidence")
    axes[1].set_ylabel("Number of Test Images")
    axes[1].set_title("Confidence Distribution: Correct vs. Incorrect Predictions")
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "confidence_reliability_analysis.png", dpi=150)
    plt.close(fig)

    return {
        "test_count": int(len(test_df)),
        "overall_accuracy": round(float(correct.mean()), 4),
        "mean_confidence_correct": round(float(max_conf[correct].mean()), 4),
        "mean_confidence_incorrect": round(float(max_conf[~correct].mean()), 4),
        "confidence_tiers": tier_stats,
        "confidently_incorrect_count_ge_075": int(len(conf_wrong_idx)),
        "confidently_incorrect_count_ge_080": int(((max_conf >= 0.80) & (~correct)).sum()),
        "confidently_incorrect_examples": confidently_incorrect,
        "ambiguous_margin_lt_005_count": int(ambig_mask.sum()),
        "ambiguous_margin_lt_005_accuracy": round(float(correct[ambig_mask].mean()), 4) if ambig_mask.sum() else None,
        "ambiguous_margin_lt_010_count": int((margins < 0.10).sum()),
        "ambiguous_margin_lt_010_accuracy": round(float(correct[margins < 0.10].mean()), 4) if (margins < 0.10).sum() else None,
        "ambiguous_examples": ambiguous_examples,
    }


def main():
    print("[*] Auditing PAD-UFES-20 labels and clinical annotations...")
    label_audit = audit_dataset_labels()

    print("[*] Evaluating confidence reliability on held-out test split (n=461)...")
    conf_audit = evaluate_confidence_reliability()

    out = {
        "dataset_label_and_annotation_audit": label_audit,
        "confidence_reliability_evaluation": conf_audit,
        "feasibility_conclusion": {
            "severity_classification_feasible": False,
            "urgency_classification_feasible": False,
            "summary": (
                "NOT FEASIBLE WITH CURRENT DATASET: PAD-UFES-20 contains diagnostic class names "
                "(ACK, BCC, MEL, NEV, SCC, SEK), biopsy boolean, symptom flags, and lesion diameters, "
                "but lacks clinical severity grades, cancer staging (Breslow/TNM), patient outcomes, "
                "or clinician urgency labels. Disease class alone and softmax confidence cannot substitute "
                "for clinical severity."
            ),
        },
    }
    out_path = REPORTS_DIR / "risk_feasibility_audit.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"[*] Audit saved to {out_path}")
    print("    - Confidence tiers:", conf_audit["confidence_tiers"])
    print("    - Confidently incorrect (>=0.75):", conf_audit["confidently_incorrect_count_ge_075"])
    print("    - Ambiguous (margin <0.05):", conf_audit["ambiguous_margin_lt_005_count"], "acc:", conf_audit["ambiguous_margin_lt_005_accuracy"])


if __name__ == "__main__":
    main()

