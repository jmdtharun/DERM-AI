"""
Comprehensive EDA, Dataset Audit, Patient-Level Split Verification,
Image Quality Calibration Audit, and Lesion-Localization Annotation Audit
for PAD-UFES-20 (DermAI).
"""

import hashlib
import json
import os
import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.model_selection import GroupShuffleSplit

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
from image_quality import assess_image_quality, CONFIG as IQ_CONFIG

DATASET_ROOT = Path(os.getenv("DERMAI_DATASET_ROOT", "E:/infosys/zr7vgbcyr2-1"))
REPORTS_DIR = BACKEND_DIR / "reports"
SPLITS_DIR = REPORTS_DIR / "splits"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
SPLITS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 42


def build_image_index(dataset_root: Path) -> dict[str, Path]:
    index = {}
    for root, _, filenames in os.walk(dataset_root):
        for fn in filenames:
            if fn.lower().endswith((".png", ".jpg", ".jpeg")):
                index.setdefault(fn.lower(), Path(root) / fn)
    return index


def main():
    meta_path = DATASET_ROOT / "metadata.csv"
    if not meta_path.is_file():
        raise FileNotFoundError(f"Dataset metadata not found at {meta_path}")

    df = pd.read_csv(meta_path)
    print(f"[*] Loaded metadata: {len(df)} rows, {len(df.columns)} columns")

    # 1. Annotation audit for lesion localization
    cols = df.columns.tolist()
    bbox_cols = [c for c in cols if any(k in c.lower() for k in ("bbox", "box", "x1", "y1", "mask", "seg", "coord"))]
    mask_files = [
        str(p) for p in DATASET_ROOT.rglob("*")
        if p.is_file() and any(k in p.name.lower() for k in ("mask", "seg", "bbox", "coco", "yolo", "xml"))
    ]
    localization_audit = {
        "metadata_columns": cols,
        "localization_columns_found": bbox_cols,
        "mask_or_annotation_files_found": mask_files,
        "has_bounding_boxes": len(bbox_cols) > 0,
        "has_segmentation_masks": len(mask_files) > 0,
        "audit_conclusion": (
            "BLOCKED_BY_MISSING_ANNOTATIONS: PAD-UFES-20 provides image-level diagnostic labels "
            "and clinical lesion diameters (diameter_1, diameter_2 in mm) only. No bounding boxes "
            "or pixel-level segmentation masks exist in the dataset."
        ),
        "recommended_alternative": (
            "Use Grad-CAM spatial saliency overlays on the trained classifier for exploratory visual "
            "attribution (explicitly labeled as non-segmentation), and use ISIC 2018 Task 1 / HAM10000 "
            "segmentation masks if supervised lesion segmentation is approved in a later milestone."
        ),
    }

    # 2. Match images & check missing values
    image_index = build_image_index(DATASET_ROOT)
    df["img_id"] = df["img_id"].astype(str).str.strip()
    df["diagnostic"] = df["diagnostic"].astype(str).str.strip()
    df["patient_id"] = df["patient_id"].astype(str).str.strip()
    df["image_path"] = df["img_id"].map(lambda x: str(image_index.get(Path(x).name.lower(), "")) or None)

    matched_count = int(df["image_path"].notna().sum())
    missing_values = {col: int(df[col].isna().sum()) for col in df.columns}

    # 3. Class distribution
    counts = df["diagnostic"].value_counts()
    total = len(df)
    class_dist = []
    for cls_name, cnt in counts.items():
        sub = df[df["diagnostic"] == cls_name]
        class_dist.append({
            "class": cls_name,
            "count": int(cnt),
            "percentage": round(float(cnt) / total * 100, 2),
            "unique_patients": int(sub["patient_id"].nunique()),
            "biopsed_count": int(sub["biopsed"].sum()),
            "biopsed_pct": round(float(sub["biopsed"].mean()) * 100, 1),
        })

    # 4. Reproducible patient-level split matching DermAI_Train_Model_Fixed.ipynb
    valid_df = df.dropna(subset=["image_path", "diagnostic", "patient_id"]).copy()
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
    tr_idx, te_idx = next(splitter.split(valid_df, groups=valid_df["patient_id"]))
    train_df, test_df = valid_df.iloc[tr_idx].copy(), valid_df.iloc[te_idx].copy()

    val_splitter = GroupShuffleSplit(n_splits=1, test_size=0.15, random_state=SEED)
    fit_idx, val_idx = next(val_splitter.split(train_df, groups=train_df["patient_id"]))
    fit_df = train_df.iloc[fit_idx].copy().reset_index(drop=True)
    val_df = train_df.iloc[val_idx].copy().reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    p_fit = set(fit_df["patient_id"])
    p_val = set(val_df["patient_id"])
    p_test = set(test_df["patient_id"])
    assert not (p_fit & p_val) and not (p_fit & p_test) and not (p_val & p_test)

    fit_df.to_csv(SPLITS_DIR / "fit_split.csv", index=False)
    val_df.to_csv(SPLITS_DIR / "val_split.csv", index=False)
    test_df.to_csv(SPLITS_DIR / "test_split.csv", index=False)

    split_summary = {
        "seed": SEED,
        "method": "GroupShuffleSplit on patient_id (80/20 train-test, then 85/15 fit-val)",
        "fit": {"images": len(fit_df), "patients": len(p_fit), "counts": fit_df["diagnostic"].value_counts().to_dict()},
        "val": {"images": len(val_df), "patients": len(p_val), "counts": val_df["diagnostic"].value_counts().to_dict()},
        "test": {"images": len(test_df), "patients": len(p_test), "counts": test_df["diagnostic"].value_counts().to_dict()},
        "patient_overlap_fit_val": len(p_fit & p_val),
        "patient_overlap_fit_test": len(p_fit & p_test),
        "patient_overlap_val_test": len(p_val & p_test),
    }

    # 5. Full dataset image audit (dimensions, hashes, EXIF, quality metrics)
    print("[*] Auditing image quality, dimensions, contrast, and MD5 hashes across all 2,298 images...")
    widths, heights, blurs, brightnesses, contrasts = [], [], [], [], []
    formats, modes = {}, {}
    iq_statuses = {"good_quality": 0, "acceptable_quality": 0, "poor_quality": 0, "invalid": 0}
    iq_issues_count = {}
    corrupt_files = []
    hashes = {}
    duplicate_hashes = []
    exif_rotated_count = 0

    from image_quality import SERIOUS as IQ_SERIOUS
    for step_idx, (_, row) in enumerate(valid_df.iterrows(), start=1):
        if step_idx % 500 == 0:
            print(f"    ... audited {step_idx}/{len(valid_df)} images", flush=True)
        p = Path(row["image_path"])
        try:
            raw = p.read_bytes()
            h = hashlib.md5(raw).hexdigest()
            if h in hashes:
                duplicate_hashes.append((hashes[h], row["img_id"]))
            else:
                hashes[h] = row["img_id"]

            with Image.open(p) as im:
                formats[im.format] = formats.get(im.format, 0) + 1
                modes[im.mode] = modes.get(im.mode, 0) + 1
                exif = im.getexif()
                if exif and exif.get(274, 1) != 1:
                    exif_rotated_count += 1

            # Decode once with OpenCV and compute quality metrics matching image_quality.py
            if len(raw) == 0 or len(raw) > IQ_CONFIG["max_file_mb"] * 1024 * 1024:
                iq_statuses["invalid"] += 1
                continue
            arr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
            if arr is None:
                corrupt_files.append(row["img_id"])
                iq_statuses["invalid"] += 1
                continue

            height, width = arr.shape[:2]
            gray = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
            blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            brightness = float(gray.mean())
            contrasts.append(float(gray.std()))
            dark_fraction = float(np.mean(gray <= IQ_CONFIG["dark_pixel_max"]))
            bright_fraction = float(np.mean(gray >= IQ_CONFIG["bright_pixel_min"]))

            issues = []
            if width < IQ_CONFIG["min_width"] or height < IQ_CONFIG["min_height"]:
                issues.append("low_resolution")
            if blur_score < IQ_CONFIG["blur_poor_below"]:
                issues.append("possible_blur")
            if brightness < IQ_CONFIG["brightness_poor_below"]:
                issues.append("possible_underexposure")
            if brightness > IQ_CONFIG["brightness_poor_above"]:
                issues.append("possible_overexposure")
            if dark_fraction > IQ_CONFIG["extreme_fraction_warn"]:
                issues.append("large_dark_region")
            if bright_fraction > IQ_CONFIG["extreme_fraction_warn"]:
                issues.append("large_bright_region")

            if any(i in IQ_SERIOUS for i in issues):
                status = "poor_quality"
            elif issues:
                status = "acceptable_quality"
            else:
                status = "good_quality"

            iq_statuses[status] = iq_statuses.get(status, 0) + 1
            for iss in issues:
                iq_issues_count[iss] = iq_issues_count.get(iss, 0) + 1

            widths.append(width)
            heights.append(height)
            blurs.append(round(blur_score, 2))
            brightnesses.append(round(brightness, 2))
        except Exception as exc:
            corrupt_files.append(f"{row['img_id']}: {exc}")

    # Check if any exact MD5 duplicate crosses splits
    split_lookup = {}
    for s_name, s_df in (("fit", fit_df), ("val", val_df), ("test", test_df)):
        for img_id in s_df["img_id"]:
            split_lookup[img_id] = s_name
    cross_split_dups = [
        (a, split_lookup.get(a), b, split_lookup.get(b))
        for a, b in duplicate_hashes
        if split_lookup.get(a) != split_lookup.get(b)
    ]

    quality_summary = {
        "total_audited": len(valid_df),
        "corrupt_files": corrupt_files,
        "formats": formats,
        "color_modes": modes,
        "exif_non_default_orientation_count": exif_rotated_count,
        "exact_md5_duplicate_pairs": len(duplicate_hashes),
        "cross_split_md5_duplicates": cross_split_dups,
        "width_stats": {"min": int(min(widths)), "median": float(np.median(widths)), "max": int(max(widths))},
        "height_stats": {"min": int(min(heights)), "median": float(np.median(heights)), "max": int(max(heights))},
        "blur_laplacian_stats": {
            "min": round(float(np.min(blurs)), 2),
            "p10": round(float(np.percentile(blurs, 10)), 2),
            "median": round(float(np.median(blurs)), 2),
            "mean": round(float(np.mean(blurs)), 2),
            "max": round(float(np.max(blurs)), 2),
        },
        "brightness_stats": {
            "min": round(float(np.min(brightnesses)), 2),
            "p10": round(float(np.percentile(brightnesses, 10)), 2),
            "median": round(float(np.median(brightnesses)), 2),
            "mean": round(float(np.mean(brightnesses)), 2),
            "p90": round(float(np.percentile(brightnesses, 90)), 2),
            "max": round(float(np.max(brightnesses)), 2),
        },
        "contrast_std_stats": {
            "min": round(float(np.min(contrasts)), 2),
            "median": round(float(np.median(contrasts)), 2),
            "mean": round(float(np.mean(contrasts)), 2),
            "max": round(float(np.max(contrasts)), 2),
        },
        "provisional_config_used": IQ_CONFIG,
        "provisional_status_counts": iq_statuses,
        "provisional_issue_counts": iq_issues_count,
    }

    # 6. Generate Charts
    # Chart 1: Class Distribution
    plt.figure(figsize=(9, 5))
    cls_names = [d["class"] for d in class_dist]
    cls_counts = [d["count"] for d in class_dist]
    cls_pcts = [d["percentage"] for d in class_dist]
    bars = plt.bar(cls_names, cls_counts, color=["#0f766e", "#0284c7", "#6366f1", "#14b8a6", "#f59e0b", "#dc2626"])
    for bar, cnt, pct in zip(bars, cls_counts, cls_pcts):
        plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 15, f"{cnt}\n({pct}%)", ha="center", va="bottom", fontsize=9)
    plt.title(f"PAD-UFES-20 Class Distribution (Total = {total} Images)")
    plt.xlabel("Diagnostic Class")
    plt.ylabel("Number of Images")
    plt.ylim(0, max(cls_counts) * 1.18)
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "class_distribution.png", dpi=150)
    plt.close()

    # Chart 2: Image Quality Distributions
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    axes[0].hist(np.clip(blurs, 0, 500), bins=40, color="#0284c7", edgecolor="white")
    axes[0].axvline(IQ_CONFIG["blur_poor_below"], color="red", linestyle="--", label=f"Threshold={IQ_CONFIG['blur_poor_below']}")
    axes[0].set_title("Blur Score (Laplacian Variance, clipped 500)")
    axes[0].set_xlabel("Variance")
    axes[0].legend()

    axes[1].hist(brightnesses, bins=40, color="#0f766e", edgecolor="white")
    axes[1].axvline(IQ_CONFIG["brightness_poor_below"], color="red", linestyle="--", label=f"Low={IQ_CONFIG['brightness_poor_below']}")
    axes[1].axvline(IQ_CONFIG["brightness_poor_above"], color="orange", linestyle="--", label=f"High={IQ_CONFIG['brightness_poor_above']}")
    axes[1].set_title("Mean Brightness (0-255)")
    axes[1].set_xlabel("Mean Grayscale Intensity")
    axes[1].legend()

    axes[2].hist(contrasts, bins=40, color="#6366f1", edgecolor="white")
    axes[2].set_title("Contrast (Grayscale Std Dev)")
    axes[2].set_xlabel("Std Dev")

    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "image_quality_distributions.png", dpi=150)
    plt.close()

    # Chart 3: Sample Image Gallery across all 6 classes
    sample_dir = BACKEND_DIR / "sample_images"
    classes_alpha = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]
    fig, axes = plt.subplots(2, 3, figsize=(12, 8))
    for ax, c in zip(axes.flat, classes_alpha):
        c_imgs = sorted((sample_dir / c).glob("*.png"))
        if c_imgs:
            with Image.open(c_imgs[0]) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                ax.imshow(im)
            ax.set_title(f"{c} — {c_imgs[0].name}", fontsize=10)
        ax.axis("off")
    plt.suptitle("PAD-UFES-20 Representative Gallery (All 6 Target Classes)", fontsize=13)
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / "sample_gallery_6classes.png", dpi=150)
    plt.close()

    summary = {
        "dataset_root": str(DATASET_ROOT),
        "total_metadata_rows": total,
        "matched_images": matched_count,
        "missing_values": missing_values,
        "class_distribution": class_dist,
        "patient_level_splits": split_summary,
        "image_quality_audit": quality_summary,
        "lesion_localization_audit": localization_audit,
    }
    with open(REPORTS_DIR / "eda_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("[*] EDA, splits, quality calibration audit, and charts saved to DermAI_Backend/reports/")
    print("    - Class distribution:", {d["class"]: d["count"] for d in class_dist})
    print("    - Patient splits:", split_summary["fit"]["images"], "fit /", split_summary["val"]["images"], "val /", split_summary["test"]["images"], "test")
    print("    - Provisional quality statuses:", iq_statuses)
    print("    - Corrupt files:", len(corrupt_files), "| Exact MD5 duplicates:", len(duplicate_hashes))


if __name__ == "__main__":
    main()
