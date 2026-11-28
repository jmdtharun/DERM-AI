# DermAI Image Preprocessing & Quality Assessment Module

This package (`DermAI_Backend/preprocessing/`) standardizes all clinical skin lesion images before they enter the classification, explainability, and evaluation pipelines.

## Module Structure

```
preprocessing/
├── __init__.py           # Unified package exports
├── image_quality.py      # Pre-inference computer vision quality screening
├── pipeline.py           # EXIF correction, RGB conversion, bilinear resizing
└── README.md             # Technical documentation and mathematical formulas
```

---

## 1. Quality Assessment Pipeline (`image_quality.py`)

Prior to running neural network inference, every uploaded image is subjected to automated technical screening:

1. **Optical Sharpness & Blur ($\sigma^2_{\text{Laplacian}}$):**
   * Grayscale image $I$ is convolved with the $3 \times 3$ discrete Laplacian operator:
     $$\Delta I = \frac{\partial^2 I}{\partial x^2} + \frac{\partial^2 I}{\partial y^2}$$
   * Saliency focus variance is computed: $\text{Var}(\Delta I) = \frac{1}{N} \sum ((\Delta I)_{i,j} - \mu_{\Delta I})^2$.
   * Images with $\text{Var}(\Delta I) < 50$ are flagged as `possible_blur`.
2. **Mean Luminance & Exposure:**
   * Mean brightness $\mu = \frac{1}{N}\sum I_{i,j}$.
   * $\mu < 40$: Flagged as `possible_underexposure`.
   * $\mu > 215$: Flagged as `possible_overexposure`.
3. **Pixel Saturation / Shadow Clipping:**
   * Dark clipping: Fraction of pixels $\le 10$.
   * Bright clipping: Fraction of pixels $\ge 245$.
   * If either exceeds $50\%$, a regional warning is raised.
4. **Resolution Gate:**
   * Enforces minimum spatial dimensions of $224 \times 224$ pixels.

---

## 2. Image Preprocessing Pipeline (`pipeline.py`)

Transforms raw image files into tensor inputs suitable for EfficientNet-B0, EfficientNetV2, Vision Transformers, and Grad-CAM:

1. **Integrity & MIME Check:** Verifies valid decoding (handles corrupted/empty images gracefully).
2. **EXIF Transposition:** Corrects smartphone camera orientation tags to prevent inverted anatomical views.
3. **RGB Normalization:** Converts any color space (RGBA, CMYK, Grayscale) strictly to 3-channel RGB.
4. **Bilinear Resampling:** Scales image to exactly $224 \times 224 \times 3$.
5. **Tensor Casting:** Produces contiguous `float32` arrays with finite validation.

---

## 3. Usage Example

```python
from preprocessing import assess_image_quality, preprocess_image

# 1. Screen uploaded image quality
quality_report = assess_image_quality("uploads/lesion_sample.png")
if quality_report["status"] == "poor_quality":
    print("Warning: Quality issues detected:", quality_report["issues"])

# 2. Preprocess for neural network inference
image_tensor, metadata = preprocess_image("uploads/lesion_sample.png", target_size=(224, 224))
print("Ready tensor shape:", image_tensor.shape)  # (224, 224, 3)
```

