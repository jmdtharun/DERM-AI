"""
Evaluate the trained EfficientNetB0 checkpoint (dermai_skin_model.keras) on the
patient-level validation and held-out test splits, and perform confidence
calibration (Temperature Scaling fitted on validation data only).
"""

import json
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from inference import load_model_artifact, preprocess_image

REPORTS_DIR = BACKEND_DIR / "reports"
SPLITS_DIR = REPORTS_DIR / "splits"


def predict_split(df: pd.DataFrame, model, class_to_id: dict[str, int]) -> tuple[np.ndarray, np.ndarray, float]:
    """Run batch inference with exact preprocessing and measure latency."""
    images = []
    y_true = []
    t0 = time.perf_counter()
    for _, row in df.iterrows():
        arr, _ = preprocess_image(row["image_path"])
        images.append(arr)
        y_true.append(class_to_id[str(row["diagnostic"]).strip()])
    batch = np.stack(images, axis=0)
    t_inf_start = time.perf_counter()
    probs = model.predict(batch, batch_size=32, verbose=0)
    t_inf_end = time.perf_counter()
    avg_inf_ms = (t_inf_end - t_inf_start) / len(df) * 1000.0
    return np.asarray(y_true, dtype=np.int64), np.asarray(probs, dtype=np.float64), avg_inf_ms


def compute_ece_and_bins(y_true: np.ndarray, probs: np.ndarray, n_bins: int = 10):
    confidences = probs.max(axis=1)
    predictions = probs.argmax(axis=1)
    accuracies = (predictions == y_true).astype(np.float64)

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    bins_info = []
    n = len(y_true)
    for i in range(n_bins):
        lo, hi = bin_edges[i], bin_edges[i + 1]
        if i == 0:
            mask = (confidences >= lo) & (confidences <= hi)
        else:
            mask = (confidences > lo) & (confidences <= hi)
        cnt = int(mask.sum())
        if cnt > 0:
            avg_conf = float(confidences[mask].mean())
            avg_acc = float(accuracies[mask].mean())
            ece += (cnt / n) * abs(avg_acc - avg_conf)
            bins_info.append({
                "bin": f"{lo:.1f}-{hi:.1f}",
                "count": cnt,
                "avg_confidence": round(avg_conf, 4),
                "avg_accuracy": round(avg_acc, 4),
            })
        else:
            bins_info.append({
                "bin": f"{lo:.1f}-{hi:.1f}",
                "count": 0,
                "avg_confidence": None,
                "avg_accuracy": None,
            })
    return float(ece), bins_info


def multiclass_brier(y_true: np.ndarray, probs: np.ndarray) -> float:
    one_hot = np.zeros_like(probs)
    one_hot[np.arange(len(y_true)), y_true] = 1.0
    return float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))


def nll_loss(y_true: np.ndarray, probs: np.ndarray) -> float:
    clipped = np.clip(probs[np.arange(len(y_true)), y_true], 1e-12, 1.0)
    return float(-np.mean(np.log(clipped)))


def apply_temperature(probs: np.ndarray, temperature: float) -> np.ndarray:
    log_p = np.log(np.clip(probs, 1e-12, 1.0)) / temperature
    log_p -= log_p.max(axis=1, keepdims=True)
    exp_p = np.exp(log_p)
    return exp_p / exp_p.sum(axis=1, keepdims=True)


def main():
    val_csv = SPLITS_DIR / "val_split.csv"
    test_csv = SPLITS_DIR / "test_split.csv"
    if not val_csv.is_file() or not test_csv.is_file():
        raise FileNotFoundError("Split CSVs not found. Run scripts/run_eda_and_audit.py first.")

    val_df = pd.read_csv(val_csv)
    test_df = pd.read_csv(test_csv)
    model, class_labels, _ = load_model_artifact()

    class_names = [class_labels[str(i)] for i in range(len(class_labels))]
    class_to_id = {name: i for i, name in enumerate(class_names)}

    print(f"[*] Running inference on validation split ({len(val_df)} images)...")
    y_val, val_probs, val_ms = predict_split(val_df, model, class_to_id)

    print(f"[*] Running inference on held-out test split ({len(test_df)} images)...")
    y_test, test_probs, test_ms = predict_split(test_df, model, class_to_id)

    y_pred = test_probs.argmax(axis=1)
    acc = float(accuracy_score(y_test, y_pred))
    bal_acc = float(balanced_accuracy_score(y_test, y_pred))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
    report_dict = classification_report(
        y_test, y_pred, labels=list(range(len(class_names))), target_names=class_names, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_test, y_pred, labels=list(range(len(class_names))))

    # Fit temperature scaling on validation split ONLY
    res = minimize_scalar(
        lambda t: nll_loss(y_val, apply_temperature(val_probs, t)),
        bounds=(0.1, 10.0),
        method="bounded",
    )
    best_temp = float(res.x)

    val_ece_before, _ = compute_ece_and_bins(y_val, val_probs)
    val_ece_after, _ = compute_ece_and_bins(y_val, apply_temperature(val_probs, best_temp))

    test_probs_cal = apply_temperature(test_probs, best_temp)
    test_ece_before, test_bins_before = compute_ece_and_bins(y_test, test_probs)
    test_ece_after, test_bins_after = compute_ece_and_bins(y_test, test_probs_cal)

    test_brier_before = multiclass_brier(y_test, test_probs)
    test_brier_after = multiclass_brier(y_test, test_probs_cal)
    test_nll_before = nll_loss(y_test, test_probs)
    test_nll_after = nll_loss(y_test, test_probs_cal)

    # Plot Confusion Matrix
    fig, ax = plt.subplots(figsize=(7.5, 6))
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    plt.colorbar(im, ax=ax)
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names)
    ax.set_yticklabels(class_names)
    thresh = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(
                j, i, str(cm[i, j]),
                ha="center", va="center",
                color="white" if cm[i, j] > thresh else "black",
                fontsize=10,
            )
    ax.set_title(f"EfficientNetB0 Held-Out Test Confusion Matrix (n={len(y_test)}, Acc={acc:.1%})")
    ax.set_xlabel("Predicted Class")
    ax.set_ylabel("True Class")
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    # Plot Reliability Diagram (Before vs After Temperature Scaling)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.plot([0, 1], [0, 1], "k--", label="Perfect Calibration")

    for label, bins, color, marker in [
        (f"Uncalibrated Test (ECE={test_ece_before:.3f})", test_bins_before, "#dc2626", "o"),
        (f"Temp-Scaled Test T={best_temp:.2f} (ECE={test_ece_after:.3f})", test_bins_after, "#0f766e", "s"),
    ]:
        xs = [b["avg_confidence"] for b in bins if b["count"] > 0]
        ys = [b["avg_accuracy"] for b in bins if b["count"] > 0]
        ax.plot(xs, ys, marker=marker, linewidth=2, color=color, label=label)

    ax.set_title("Reliability Diagram — Held-Out Patient-Separated Test Set")
    ax.set_xlabel("Mean Predicted Confidence")
    ax.set_ylabel("Observed Empirical Accuracy")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.grid(alpha=0.3)
    ax.legend(loc="upper left")
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "reliability_diagram.png", dpi=150)
    plt.close(fig)

    out = {
        "model_version": "DermAI-EfficientNetB0-v1",
        "validation_images": len(y_val),
        "test_images": len(y_test),
        "inference_latency_ms_per_image": {
            "val_batch": round(val_ms, 2),
            "test_batch": round(test_ms, 2),
        },
        "test_metrics": {
            "accuracy": round(acc, 4),
            "balanced_accuracy": round(bal_acc, 4),
            "macro_f1": round(macro_f1, 4),
            "weighted_f1": round(weighted_f1, 4),
            "per_class": {c: report_dict[c] for c in class_names},
            "confusion_matrix": cm.tolist(),
            "class_order": class_names,
        },
        "calibration": {
            "method": "Temperature Scaling (fitted on validation set only)",
            "fitted_temperature": round(best_temp, 4),
            "validation_ece_before": round(val_ece_before, 4),
            "validation_ece_after": round(val_ece_after, 4),
            "test_ece_before": round(test_ece_before, 4),
            "test_ece_after": round(test_ece_after, 4),
            "test_brier_before": round(test_brier_before, 4),
            "test_brier_after": round(test_brier_after, 4),
            "test_nll_before": round(test_nll_before, 4),
            "test_nll_after": round(test_nll_after, 4),
            "test_bins_uncalibrated": test_bins_before,
            "test_bins_calibrated": test_bins_after,
        },
    }
    with open(REPORTS_DIR / "evaluation_and_calibration.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(f"[*] Test Accuracy={acc:.4f} | Balanced Acc={bal_acc:.4f} | Macro F1={macro_f1:.4f} | Latency={test_ms:.2f} ms/img")
    print(f"[*] Calibration: Temp={best_temp:.3f} | Test ECE {test_ece_before:.4f} -> {test_ece_after:.4f} | Brier {test_brier_before:.4f} -> {test_brier_after:.4f}")


if __name__ == "__main__":
    main()

