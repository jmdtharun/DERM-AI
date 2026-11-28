import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from image_quality import assess_image_quality


def save(tmp_path, name, array):
    p = tmp_path / name
    cv2.imwrite(str(p), array)
    return str(p)


def sharp_image():
    rng = np.random.default_rng(0)
    return rng.integers(60, 200, (300, 300, 3), dtype=np.uint8)


def test_missing_file(tmp_path):
    r = assess_image_quality(str(tmp_path / "nope.png"))
    assert r["status"] == "invalid"
    assert "file_not_found" in r["issues"]


def test_empty_file(tmp_path):
    p = tmp_path / "empty.png"
    p.write_bytes(b"")
    r = assess_image_quality(str(p))
    assert r["status"] == "invalid"
    assert "empty_file" in r["issues"]


def test_corrupted_file(tmp_path):
    p = tmp_path / "bad.png"
    p.write_text("this is not an image")
    r = assess_image_quality(str(p))
    assert r["status"] == "invalid"
    assert "unreadable_image" in r["issues"]


def test_flat_image_is_blurry(tmp_path):
    flat = np.full((300, 300, 3), 150, dtype=np.uint8)
    r = assess_image_quality(save(tmp_path, "flat.png", flat))
    assert r["status"] == "poor_quality"
    assert "possible_blur" in r["issues"]


def test_dark_image(tmp_path):
    dark = (sharp_image() // 10).astype(np.uint8)
    r = assess_image_quality(save(tmp_path, "dark.png", dark))
    assert "possible_underexposure" in r["issues"]


def test_bright_image(tmp_path):
    bright = np.clip(sharp_image().astype(int) + 90, 0, 255).astype(np.uint8)
    r = assess_image_quality(save(tmp_path, "bright.png", bright))
    assert "possible_overexposure" in r["issues"]


def test_small_image(tmp_path):
    small = sharp_image()[:100, :100]
    r = assess_image_quality(save(tmp_path, "small.png", small))
    assert "low_resolution" in r["issues"]
    assert r["status"] == "poor_quality"


def test_good_image(tmp_path):
    r = assess_image_quality(save(tmp_path, "good.png", sharp_image()))
    assert r["status"] == "good_quality"
    assert r["issues"] == []