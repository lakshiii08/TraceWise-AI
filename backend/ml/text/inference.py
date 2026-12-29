from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.ml.common.evaluation import load_bundle


def predict_text(text: str, model_path: str | Path) -> dict[str, Any]:
    """Predict one message; return a probability only when the model supports it."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty string")
    bundle = load_bundle(model_path)
    model = bundle["model"]
    pred = int(model.predict([text])[0])
    result: dict[str, Any] = {
        "label": bundle["class_names"][str(pred)],
        "class_id": pred,
        "model_version": bundle["model_version"],
    }
    if hasattr(model, "predict_proba"):
        result["scam_probability"] = float(model.predict_proba([text])[0, 1])
    else:
        result["decision_score"] = float(model.decision_function([text])[0])
    return result
