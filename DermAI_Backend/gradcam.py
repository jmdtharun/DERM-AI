"""
Grad-CAM Explainability Module for DermAI EfficientNetB0 Classifier.

Uses the final convolutional output of the EfficientNetB0 backbone
('efficientnetb0' -> 'top_activation', 7x7x1280) and computes gradients
with respect to pre-softmax class logits to avoid softmax saturation.

Note: Grad-CAM highlights spatial regions influencing model scores and is
strictly an exploratory explainability visualization, NOT lesion segmentation
or clinical proof.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from PIL import Image, ImageOps

from inference import load_model_artifact, preprocess_image

TARGET_CONV_LAYER_DESC = "efficientnetb0/top_activation (final Conv2D+BN+Swish feature map, 7x7x1280)"


def compute_gradcam(
    image_path: str | Path,
    target_class_index: int | None = None,
    model: tf.keras.Model | None = None,
    class_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Compute Grad-CAM heatmap and RGB overlay for an image using the trained
    EfficientNetB0 Keras checkpoint.
    """
    if model is None or class_labels is None:
        loaded_model, loaded_labels, _ = load_model_artifact()
        model = model or loaded_model
        class_labels = class_labels or loaded_labels

    image_array, prep_meta = preprocess_image(image_path)
    img_batch = np.expand_dims(image_array, axis=0)

    # Identify backbone & classifier head layers inside dermai_skin_model.keras
    backbone = model.get_layer("efficientnetb0")
    gap_layer = None
    dropout_layer = None
    dense_layer = None
    for layer in model.layers:
        if isinstance(layer, tf.keras.layers.GlobalAveragePooling2D):
            gap_layer = layer
        elif isinstance(layer, tf.keras.layers.Dropout):
            dropout_layer = layer
        elif isinstance(layer, tf.keras.layers.Dense):
            dense_layer = layer

    if backbone is None or gap_layer is None or dense_layer is None:
        raise RuntimeError("Unexpected model architecture; could not locate EfficientNetB0 backbone and Dense head.")

    x_tensor = tf.convert_to_tensor(img_batch, dtype=tf.float32)

    with tf.GradientTape() as tape:
        conv_outputs = backbone(x_tensor, training=False)
        tape.watch(conv_outputs)
        pooled = gap_layer(conv_outputs)
        if dropout_layer is not None:
            pooled = dropout_layer(pooled, training=False)
        # Pre-softmax logits prevent vanishing gradients on high-confidence predictions
        logits = tf.linalg.matmul(pooled, dense_layer.kernel) + dense_layer.bias
        probs = tf.nn.softmax(logits, axis=-1)

        pred_idx = int(tf.argmax(probs[0]).numpy()) if target_class_index is None else int(target_class_index)
        target_score = logits[:, pred_idx]

    grads = tape.gradient(target_score, conv_outputs)
    if grads is None:
        raise RuntimeError("Grad-CAM gradient computation returned None.")

    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_map = conv_outputs[0]
    cam = tf.reduce_sum(conv_map * pooled_grads, axis=-1).numpy()
    cam = np.maximum(cam, 0.0)

    cam_max = float(cam.max())
    if cam_max > 1e-8:
        cam = cam / cam_max
    else:
        cam = np.zeros_like(cam, dtype=np.float32)

    # Load display image (EXIF-oriented RGB resized to 224x224 so spatial grid matches exact model input)
    with Image.open(image_path) as im:
        disp_rgb = np.asarray(
            ImageOps.exif_transpose(im).convert("RGB").resize((224, 224), Image.Resampling.BILINEAR),
            dtype=np.uint8,
        )

    heatmap_resized = cv2.resize(cam, (224, 224), interpolation=cv2.INTER_CUBIC)
    heatmap_resized = np.clip(heatmap_resized, 0.0, 1.0)

    # cv2.applyColorMap outputs BGR; convert to RGB explicitly before blending with RGB image
    heatmap_uint8 = np.uint8(255 * heatmap_resized)
    heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
    heatmap_rgb = cv2.cvtColor(heatmap_bgr, cv2.COLOR_BGR2RGB)

    overlay_rgb = cv2.addWeighted(disp_rgb, 0.60, heatmap_rgb, 0.40, 0)

    probs_np = probs[0].numpy()
    predicted_class = class_labels[str(pred_idx)]
    confidence_pct = round(float(probs_np[pred_idx]) * 100.0, 2)

    # Derive exploratory peak saliency coordinates from Grad-CAM heatmap (not lesion segmentation)
    peak_y, peak_x = np.unravel_index(np.argmax(heatmap_resized), heatmap_resized.shape)
    active_mask = heatmap_resized >= 0.50
    if np.any(active_mask):
        ys, xs = np.where(active_mask)
        box_w = round(float(xs.max() - xs.min() + 1) / 224.0 * 100.0, 1)
        box_h = round(float(ys.max() - ys.min() + 1) / 224.0 * 100.0, 1)
    else:
        box_w, box_h = 0.0, 0.0

    activation_region = {
        "peak_x_pct": round(float(peak_x) / 224.0 * 100.0, 1),
        "peak_y_pct": round(float(peak_y) / 224.0 * 100.0, 1),
        "hotspot_width_pct": box_w,
        "hotspot_height_pct": box_h,
        "note": "Grad-CAM saliency hotspot (>=50% peak); exploratory attribution only, not lesion segmentation.",
    }

    return {
        "image_name": Path(image_path).name,
        "target_layer": TARGET_CONV_LAYER_DESC,
        "predicted_class": predicted_class,
        "confidence_percent": confidence_pct,
        "cam_max_raw": round(cam_max, 6),
        "is_blank_cam": cam_max <= 1e-8,
        "activation_region": activation_region,
        "original_rgb": disp_rgb,
        "heatmap_rgb": heatmap_rgb,
        "overlay_rgb": overlay_rgb,
        "preprocessing": prep_meta,
    }


def save_gradcam_figure(gradcam_result: dict[str, Any], output_path: str | Path, true_class: str | None = None) -> Path:
    """Save side-by-side Original | Grad-CAM Heatmap | Overlay PNG."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
    axes[0].imshow(gradcam_result["original_rgb"])
    axes[0].set_title("Original (224x224 RGB)")
    axes[0].axis("off")

    axes[1].imshow(gradcam_result["heatmap_rgb"])
    axes[1].set_title("Grad-CAM Heatmap (JET)")
    axes[1].axis("off")

    axes[2].imshow(gradcam_result["overlay_rgb"])
    axes[2].set_title("Overlay (60% Orig / 40% CAM)")
    axes[2].axis("off")

    title_prefix = f"True: {true_class} | " if true_class else ""
    plt.suptitle(
        f"{gradcam_result['image_name']} — {title_prefix}"
        f"Pred: {gradcam_result['predicted_class']} ({gradcam_result['confidence_percent']}%)\n"
        f"Layer: {gradcam_result['target_layer']} [Exploratory saliency only, not segmentation]",
        fontsize=10,
    )
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close(fig)
    return out

