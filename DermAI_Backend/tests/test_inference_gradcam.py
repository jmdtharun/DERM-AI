import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from inference import MODEL_VERSION, load_model_artifact, predict_image, predict_image_safe
from gradcam import compute_gradcam


def test_reusable_inference_valid_and_invalid(tmp_path):
    model, labels, config = load_model_artifact()
    assert model is not None
    assert len(labels) == 6
    assert config.get("model_version") == MODEL_VERSION

    sample_img = BACKEND_DIR / "sample_images" / "MEL" / "PAT_680_1289_182.png"
    assert sample_img.is_file()

    res = predict_image(sample_img, top_n=3, model=model, class_labels=labels)
    assert res["inference_status"] == "success"
    assert res["model_version"] == MODEL_VERSION
    assert res["predicted_class"] in labels.values()
    assert len(res["top_predictions"]) == 3
    assert res["top_predictions"][0]["class_name"] == res["predicted_class"]
    assert res["predicted_at"]

    # Invalid / missing image should return structured error without crashing
    bad_file = tmp_path / "corrupt.png"
    bad_file.write_bytes(b"not-an-image")
    err_res = predict_image_safe(bad_file)
    assert err_res["inference_status"] == "error"
    assert "error" in err_res

    missing_res = predict_image_safe(tmp_path / "does_not_exist.png")
    assert missing_res["inference_status"] == "error"


def test_gradcam_non_blank_overlay():
    sample_img = BACKEND_DIR / "sample_images" / "BCC" / "PAT_46_881_939.png"
    assert sample_img.is_file()

    gcam = compute_gradcam(sample_img)
    assert gcam["is_blank_cam"] is False
    assert gcam["cam_max_raw"] > 0
    assert gcam["original_rgb"].shape == (224, 224, 3)
    assert gcam["heatmap_rgb"].shape == (224, 224, 3)
    assert gcam["overlay_rgb"].shape == (224, 224, 3)

