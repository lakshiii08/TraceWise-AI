from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from backend.ml.common.evaluation import load_bundle


def predict_url(url: str, model_path: str | Path) -> dict[str, Any]:
    """Predict one URL and return the stored class mapping and model score."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url must be a non-empty string")
    bundle = load_bundle(model_path)
    model = bundle["model"]
    pred = int(model.predict([url])[0])
    result: dict[str, Any] = {
        "label": bundle["class_names"][str(pred)],
        "class_id": pred,
        "model_version": bundle["model_version"],
    }
    if hasattr(model, "predict_proba"):
        result["phishing_probability"] = float(model.predict_proba([url])[0, 1])
    else:
        result["decision_score"] = float(np.asarray(model.decision_function([url])).ravel()[0])
    return result
