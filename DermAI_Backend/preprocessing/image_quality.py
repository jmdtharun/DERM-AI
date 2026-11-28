"""
DermAI Technical Image Quality Assessment Module
Evaluates uploaded clinical skin images for optical blur, underexposure/overexposure,
extreme pixel clipping, and minimum dimensional resolution before neural network execution.
"""

from pathlib import Path
from typing import Any, Dict, List, Set

import cv2
import numpy as np

# Calibrated technical thresholds for smartphone skin lesions
CONFIG: Dict[str, Any] = {
    "max_file_mb": 10,
    "min_width": 224,
    "min_height": 224,
    "blur_poor_below": 50,          # Laplacian variance threshold
    "brightness_poor_below": 40,    # Underexposure mean luminance threshold
    "brightness_poor_above": 215,   # Overexposure mean luminance threshold
    "extreme_fraction_warn": 0.50,  # Warning if >50% pixels are completely saturated/dark
    "dark_pixel_max": 10,
    "bright_pixel_min": 245,
}

SERIOUS: Set[str] = {
    "low_resolution",
    "possible_blur",
    "possible_underexposure",
    "possible_overexposure",
}


def _invalid_response(issue: str, message: str) -> Dict[str, Any]:
    return {"status": "invalid", "issues": [issue], "message": message}


def assess_image_quality(image_path: str, config: Dict[str, Any] = CONFIG) -> Dict[str, Any]:
    """
    Perform pre-inference computer vision checks on an uploaded skin image.
    
    Metrics:
    - Laplacian variance (Laplacian_var): Focus and optical sharpness metric.
    - Mean Luminance (Y): Average brightness across grayscale plane.
    - Clipping ratios: Proportion of extreme dark (<10) and bright (>245) pixels.
    - Minimum spatial resolution: Ensures image satisfies 224x224.
    """
    path = Path(image_path)

    if not path.is_file():
        return _invalid_response("file_not_found", "Image file does not exist.")

    data = path.read_bytes()
    if len(data) == 0:
        return _invalid_response("empty_file", "The file is empty.")
    if len(data) > config["max_file_mb"] * 1024 * 1024:
        return _invalid_response("file_too_large", "The file exceeds the 10MB maximum limit.")

    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        return _invalid_response("unreadable_image", "Image is unsupported or cannot be decoded.")

    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    brightness = float(gray.mean())
    dark_fraction = float(np.mean(gray <= config["dark_pixel_max"]))
    bright_fraction = float(np.mean(gray >= config["bright_pixel_min"]))

    issues: List[str] = []
    if width < config["min_width"] or height < config["min_height"]:
        issues.append("low_resolution")
    if blur_score < config["blur_poor_below"]:
        issues.append("possible_blur")
    if brightness < config["brightness_poor_below"]:
        issues.append("possible_underexposure")
    if brightness > config["brightness_poor_above"]:
        issues.append("possible_overexposure")
    if dark_fraction > config["extreme_fraction_warn"]:
        issues.append("large_dark_region")
    if bright_fraction > config["extreme_fraction_warn"]:
        issues.append("large_bright_region")

    if any(i in SERIOUS for i in issues):
        status = "poor_quality"
    elif issues:
        status = "acceptable_quality"
    else:
        status = "good_quality"

    if status == "poor_quality":
        message = "Image quality is too low. Please capture or upload another image."
    elif status == "acceptable_quality":
        message = "Image is usable but has minor issues. You may continue or retake it."
    else:
        message = "Image passed all technical quality checks."

    return {
        "status": status,
        "width": width,
        "height": height,
        "blur_score": round(blur_score, 2),
        "brightness": round(brightness, 2),
        "dark_fraction": round(dark_fraction, 3),
        "bright_fraction": round(bright_fraction, 3),
        "issues": issues,
        "message": message,
    }
