"""
Wednesday Task: Grad-CAM Explainability Evaluation across >= 6 real PAD-UFES-20
images (one representative from each of the 6 target diagnostic classes).
Also verifies top-3 predictions from the reusable inference module.
"""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from gradcam import compute_gradcam, save_gradcam_figure
from inference import load_model_artifact, predict_image

OUT_DIR = BACKEND_DIR / "reports" / "gradcam"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    model, class_labels, _ = load_model_artifact()
    sample_root = BACKEND_DIR / "sample_images"
    classes = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]

    results = []
    fig_grid, axes = plt.subplots(len(classes), 3, figsize=(11, 3.2 * len(classes)))

    for row_idx, cls_name in enumerate(classes):
        candidates = sorted((sample_root / cls_name).glob("*.png"))
        if not candidates:
            raise FileNotFoundError(f"No sample images found in {sample_root / cls_name}")
        img_path = candidates[0]

        pred = predict_image(img_path, top_n=3, model=model, class_labels=class_labels)
        gcam = compute_gradcam(img_path, model=model, class_labels=class_labels)

        fig_path = OUT_DIR / f"gradcam_{cls_name}_{img_path.stem}.png"
        save_gradcam_figure(gcam, fig_path, true_class=cls_name)

        # Populate combined summary grid
        axes[row_idx, 0].imshow(gcam["original_rgb"])
        axes[row_idx, 0].set_title(f"[{cls_name}] Original: {img_path.name}", fontsize=9)
        axes[row_idx, 0].axis("off")

        axes[row_idx, 1].imshow(gcam["heatmap_rgb"])
        axes[row_idx, 1].set_title("Grad-CAM Heatmap (JET)", fontsize=9)
        axes[row_idx, 1].axis("off")

        axes[row_idx, 2].imshow(gcam["overlay_rgb"])
        axes[row_idx, 2].set_title(
            f"Overlay | Pred: {pred['predicted_class']} ({pred['confidence_percent']}%)",
            fontsize=9,
        )
        axes[row_idx, 2].axis("off")

        results.append({
            "true_class": cls_name,
            "image_name": img_path.name,
            "image_path": str(img_path),
            "original_dimensions": [
                pred["preprocessing"]["original_width"],
                pred["preprocessing"]["original_height"],
            ],
            "original_mode": pred["preprocessing"]["original_mode"],
            "model_version": pred["model_version"],
            "predicted_class": pred["predicted_class"],
            "confidence_percent": pred["confidence_percent"],
            "top_3_predictions": pred["top_predictions"],
            "gradcam_target_layer": gcam["target_layer"],
            "cam_max_raw": gcam["cam_max_raw"],
            "is_blank_cam": gcam["is_blank_cam"],
            "output_figure": str(fig_path),
        })
        print(
            f"[{cls_name}] {img_path.name} -> Pred={pred['predicted_class']} "
            f"({pred['confidence_percent']}%) | CAM max={gcam['cam_max_raw']} | Saved {fig_path.name}"
        )

    plt.suptitle(
        "DermAI EfficientNetB0 Grad-CAM Evaluation (6 PAD-UFES-20 Classes)\n"
        "Exploratory Saliency Overlay — Not Lesion Segmentation or Clinical Proof",
        fontsize=12,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    grid_path = OUT_DIR / "gradcam_summary_grid.png"
    plt.savefig(grid_path, dpi=150)
    plt.close(fig_grid)

    summary_path = OUT_DIR / "gradcam_results.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "model_version": "DermAI-EfficientNetB0-v1",
                "target_layer": results[0]["gradcam_target_layer"],
                "images_evaluated": len(results),
                "combined_grid": str(grid_path),
                "results": results,
            },
            f,
            indent=2,
        )
    print(f"[*] Grad-CAM evaluation complete. Summary saved to {summary_path}")


if __name__ == "__main__":
    main()

