"""
DermAI Image Preprocessing Pipeline
Handles EXIF orientation transposition, RGB conversion, bilinear resizing to 224x224,
data type normalization, and technical metadata extraction.
"""

from pathlib import Path
from typing import Any, Dict, Tuple, Union

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


class PreprocessError(ValueError):
    """Raised when an image cannot be read, decoded, or normalized."""
    pass


def preprocess_image(
    image_path: Union[str, Path],
    target_size: Tuple[int, int] = (224, 224),
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """
    Standardize a clinical skin lesion image for neural network inference.
    
    Processing Steps:
    1. Read and verify image integrity on disk.
    2. Extract original metadata (dimensions, format, color mode).
    3. Transpose EXIF camera orientation tag to ensure correct anatomical orientation.
    4. Convert color space strictly to 3-channel RGB (stripping alpha channels or grayscale).
    5. Resize to target dimensions (default 224x224) using bilinear interpolation.
    6. Convert to float32 NumPy array and verify tensor finite values.

    Parameters:
        image_path: Absolute or relative filesystem path to the image.
        target_size: Tuple of (width, height) desired for model input. Default (224, 224).

    Returns:
        image_array: NumPy float32 array with shape (target_height, target_width, 3).
        metadata: Dictionary containing input metadata, resampling method, and tensor specs.
    """
    path = Path(image_path)
    if not path.is_file():
        raise PreprocessError(f"Image file not found: {path}")

    try:
        with Image.open(path) as img:
            orig_width, orig_height = img.size
            orig_mode = img.mode
            orig_format = img.format

            # EXIF orientation handling (vital for smartphone dermatology images)
            oriented = ImageOps.exif_transpose(img).convert("RGB")
            
            # Bilinear resampling to match EfficientNet/Transformer input resolution
            resized = oriented.resize(target_size, resample=Image.Resampling.BILINEAR)
            image_array = np.asarray(resized, dtype=np.float32)

    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise PreprocessError(f"Could not read or decode image {path.name}: {exc}") from exc

    if image_array.shape != (target_size[1], target_size[0], 3):
        raise PreprocessError(
            f"Preprocessed tensor shape {image_array.shape} does not match target ({target_size[1]}, {target_size[0]}, 3)"
        )

    if not np.all(np.isfinite(image_array)):
        raise PreprocessError("Preprocessed tensor contains NaN or infinite pixel values")

    metadata = {
        "original_width": orig_width,
        "original_height": orig_height,
        "original_mode": orig_mode,
        "original_format": orig_format,
        "target_size": list(target_size),
        "color_mode": "RGB",
        "resampling": "BILINEAR",
        "dtype": "float32",
        "pixel_min": float(np.min(image_array)),
        "pixel_max": float(np.max(image_array)),
    }
    return image_array, metadata

