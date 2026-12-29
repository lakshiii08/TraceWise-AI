from __future__ import annotations

import math
from pathlib import Path

import pytest

from backend.ml.image.inference import predict_screenshot
from backend.ml.text.inference import predict_text
from backend.ml.url.inference import predict_url


ROOT = Path(__file__).resolve().parents[2]
URL_MODEL = ROOT / "backend/models/url/url_threat.joblib"
TEXT_MODEL = ROOT / "backend/models/text/text_scam.joblib"
IMAGE_MODEL = ROOT / "backend/models/image/screenshot_phishing.joblib"
IMAGE_ROOT = ROOT / "notebooks/images/zenodo_v2"


def _check_result(result: dict, labels: set[str], score_key: str) -> None:
    assert result["label"] in labels
    assert result["class_id"] in (0, 1)
    assert result["model_version"]
    assert math.isfinite(result[score_key])
    assert 0.0 <= result[score_key] <= 1.0


def test_url_inference_bundle() -> None:
    result = predict_url("https://www.python.org/", URL_MODEL)
    assert result["label"] in {"legitimate", "phishing"}
    assert result["class_id"] in (0, 1)
    assert result["model_version"] == "url-v1"
    assert math.isfinite(result["decision_score"])


def test_url_inference_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        predict_url("  ", URL_MODEL)


def test_text_inference_bundle() -> None:
    result = predict_text("Please review the updated document when you have time.", TEXT_MODEL)
    _check_result(result, {"benign", "scam"}, "scam_probability")


def test_text_inference_rejects_empty_input() -> None:
    with pytest.raises(ValueError):
        predict_text("", TEXT_MODEL)


def test_image_inference_bundle() -> None:
    image_path = next((IMAGE_ROOT / "legitimate").glob("*.png"))
    result = predict_screenshot(image_path, IMAGE_MODEL)
    _check_result(result, {"legitimate", "phishing"}, "phishing_probability")


def test_image_inference_rejects_missing_file() -> None:
    with pytest.raises(FileNotFoundError):
        predict_screenshot(IMAGE_ROOT / "missing.png", IMAGE_MODEL)
