from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch

from backend.ml.common.evaluation import load_bundle
from backend.ml.image.cnn import ScreenshotCNN, load_screenshot


def predict_screenshot(image_path: str | Path, model_path: str | Path) -> dict[str, Any]:
    """Predict one local screenshot with the saved CNN and preprocessing contract."""
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    bundle = load_bundle(model_path)
    config = bundle["model_config"]
    model = ScreenshotCNN(tuple(config["channels"]), float(config["dropout"]))
    model.load_state_dict(bundle["model_state"])
    model.eval()
    tensor = load_screenshot(path).unsqueeze(0)
    with torch.inference_mode():
        score = float(torch.sigmoid(model(tensor))[0])
    class_id = int(score >= 0.5)
    return {
        "label": bundle["class_names"][str(class_id)],
        "class_id": class_id,
        "phishing_probability": score,
        "model_version": bundle["model_version"],
    }
