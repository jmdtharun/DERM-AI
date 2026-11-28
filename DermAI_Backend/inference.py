"""
Reusable inference module for DermAI EfficientNetB0 skin lesion classifier.
Handles model artifact loading, deterministic preprocessing, Top-N ranked
prediction formatting, and structured error handling.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import tensorflow as tf
from PIL import Image, ImageOps, UnidentifiedImageError

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "model"
MODEL_PATH = MODEL_DIR / "dermai_skin_model.keras"
LABELS_PATH = MODEL_DIR / "labels.json"
CONFIG_PATH = MODEL_DIR / "model_config.json"

MODEL_VERSION = "DermAI-EfficientNetB0-v1"
TARGET_SIZE = (224, 224)

_CACHED_MODEL: tf.keras.Model | None = None
_CACHED_LABELS: dict[str, str] | None = None
_CACHED_CONFIG: dict[str, Any] | None = None


class InferenceInputError(ValueError):
    """Raised when an input image cannot be opened or decoded for inference."""


class InferenceExecutionError(RuntimeError):
    """Raised when the model produces invalid or failed inference outputs."""


def load_model_artifact(force_reload: bool = False) -> tuple[tf.keras.Model, dict[str, str], dict[str, Any]]:
    """Load and validate the Keras checkpoint, label mapping, and config."""
    global _CACHED_MODEL, _CACHED_LABELS, _CACHED_CONFIG

    if not force_reload and _CACHED_MODEL is not None and _CACHED_LABELS is not None:
        return _CACHED_MODEL, _CACHED_LABELS, _CACHED_CONFIG or {}

    if not MODEL_PATH.is_file():
        raise RuntimeError(f"Model file not found: {MODEL_PATH}")
    if not LABELS_PATH.is_file():
        raise RuntimeError(f"Labels file not found: {LABELS_PATH}")

    with open(LABELS_PATH, "r", encoding="utf-8") as f:
        labels = json.load(f)

    expected_labels = {"0", "1", "2", "3", "4", "5"}
    if set(labels.keys()) != expected_labels:
        raise RuntimeError("labels.json must contain class indices 0 through 5")

    model = tf.keras.models.load_model(MODEL_PATH)
    if model.output_shape[-1] != len(labels):
        raise RuntimeError("The number of model outputs does not match labels.json")

    config: dict[str, Any] = {}
    if CONFIG_PATH.is_file():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)

    _CACHED_MODEL = model
    _CACHED_LABELS = labels
    _CACHED_CONFIG = config
    return model, labels, config


from preprocessing import PreprocessError, preprocess_image as _preprocess_image


def preprocess_image(image_path: str | Path, target_size: tuple[int, int] = TARGET_SIZE) -> tuple[np.ndarray, dict[str, Any]]:
    """
    Decode, EXIF-orient, convert to RGB, and resize an image to (224, 224) float32
    delegated to the modular preprocessing package.
    """
    try:
        return _preprocess_image(image_path, target_size=target_size)
    except PreprocessError as exc:
        raise InferenceInputError(str(exc)) from exc


def get_top_predictions(
    probabilities: np.ndarray,
    class_labels: dict[str, str],
    top_n: int = 3,
) -> list[dict[str, Any]]:
    """Return the Top-N ranked predictions sorted by descending model score."""
    k = max(1, min(int(top_n), len(class_labels)))
    sorted_indices = np.argsort(probabilities)[::-1][:k]
    results = []
    for rank, idx in enumerate(sorted_indices, start=1):
        prob = float(probabilities[int(idx)])
        results.append({
            "rank": rank,
            "class_name": class_labels[str(int(idx))],
            "score": round(prob, 4),
            "percentage": round(prob * 100.0, 2),
        })
    return results


def assess_prediction_reliability(
    top_predictions: list[dict[str, Any]],
    confidence: float,
) -> dict[str, Any]:
    """
    Evaluate confidence tier and Top-1 vs Top-2 margin without fabricating
    unsupported clinical severity, staging, or urgency scores.
    """
    conf_pct = round(float(confidence) * 100.0, 2)
    if conf_pct >= 80.0:
        confidence_tier = "Very High (>=80%)"
    elif conf_pct >= 60.0:
        confidence_tier = "High (60-80%)"
    elif conf_pct >= 40.0:
        confidence_tier = "Moderate (40-60%)"
    else:
        confidence_tier = "Low (<40%)"

    if len(top_predictions) >= 2:
        margin_pct = round(float(top_predictions[0]["percentage"]) - float(top_predictions[1]["percentage"]), 2)
    else:
        margin_pct = conf_pct

    is_ambiguous = margin_pct < 10.0 or conf_pct < 50.0
    if margin_pct < 10.0:
        ambiguity_notice = (
            f"Ambiguous output: top two classes ({top_predictions[0]['class_name']} vs. "
            f"{top_predictions[1]['class_name']}) differ by only {margin_pct} percentage points."
        )
    elif conf_pct < 50.0:
        ambiguity_notice = (
            f"Low model confidence ({conf_pct}%): predicted score is spread across multiple conditions."
        )
    else:
        ambiguity_notice = None

    return {
        "severity_classification_supported": False,
        "severity_status": "Not supported — PAD-UFES-20 provides lesion class names only (no severity grades, staging, or outcomes).",
        "confidence_tier": confidence_tier,
        "top1_top2_margin_pct": margin_pct,
        "is_ambiguous": is_ambiguous,
        "ambiguity_notice": ambiguity_notice,
        "limitation_statement": (
            "Severity, clinical stage, and urgency cannot be determined from PAD-UFES-20 labels "
            "or model confidence scores. Output is an experimental educational prediction only."
        ),
    }


def predict_image(
    image_path: str | Path,
    top_n: int = 3,
    model: tf.keras.Model | None = None,
    class_labels: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Run full preprocessing and inference on an image file and return structured
    prediction results including Top-N classes, confidence reliability/ambiguity,
    model version, and timestamp (without fabricating unsupported severity scores).
    """
    if model is None or class_labels is None:
        loaded_model, loaded_labels, _ = load_model_artifact()
        model = model or loaded_model
        class_labels = class_labels or loaded_labels

    image_array, prep_meta = preprocess_image(image_path)

    try:
        predictions = model.predict(np.expand_dims(image_array, axis=0), verbose=0)[0]
    except Exception as exc:
        raise InferenceExecutionError(f"Model inference failed: {exc}") from exc

    if predictions.shape != (len(class_labels),) or not np.all(np.isfinite(predictions)):
        raise InferenceExecutionError("The model returned invalid prediction values")

    predicted_index = int(np.argmax(predictions))
    predicted_class = class_labels[str(predicted_index)]
    confidence = float(predictions[predicted_index])
    top_predictions = get_top_predictions(predictions, class_labels, top_n=top_n)
    class_probs = {
        class_labels[str(i)]: round(float(p) * 100.0, 2)
        for i, p in enumerate(predictions)
    }
    prediction_reliability = assess_prediction_reliability(top_predictions, confidence)

    return {
        "inference_status": "success",
        "model_version": MODEL_VERSION,
        "predicted_class": predicted_class,
        "confidence": confidence,
        "confidence_percent": round(confidence * 100.0, 2),
        "top_predictions": top_predictions,
        "class_probabilities": class_probs,
        "prediction_reliability": prediction_reliability,
        "predicted_at": datetime.now(timezone.utc).isoformat(),
        "preprocessing": prep_meta,
    }


def predict_image_safe(image_path: str | Path, top_n: int = 3) -> dict[str, Any]:
    """Non-throwing wrapper around predict_image for batch scripts and CLI use."""
    try:
        return predict_image(image_path, top_n=top_n)
    except (InferenceInputError, InferenceExecutionError) as exc:
        return {
            "inference_status": "error",
            "model_version": MODEL_VERSION,
            "error": str(exc),
            "predicted_at": datetime.now(timezone.utc).isoformat(),
        }

