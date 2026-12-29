from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def evaluate_predictions(y_true: Any, y_pred: Any, scores: Any | None = None) -> dict[str, Any]:
    """Return JSON-safe binary classification metrics and per-class detail."""
    y_true = np.asarray(y_true)
    y_pred = np.asarray(y_pred)
    labels = sorted(np.unique(y_true).tolist())
    result: dict[str, Any] = {
        "n": int(y_true.size),
        "labels": labels,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "classification_report": classification_report(
            y_true, y_pred, output_dict=True, zero_division=0
        ),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
    }
    if scores is not None and len(labels) == 2:
        scores = np.asarray(scores, dtype=float)
        result["average_precision"] = float(average_precision_score(y_true, scores))
        result["roc_auc"] = float(roc_auc_score(y_true, scores))
    return result


def save_bundle(path: str | Path, payload: dict[str, Any]) -> Path:
    """Atomically save a versioned joblib bundle beneath the model directory."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload.setdefault("created_at_utc", datetime.now(timezone.utc).isoformat())
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    joblib.dump(payload, temporary, compress=3)
    temporary.replace(destination)
    return destination


def load_bundle(path: str | Path) -> dict[str, Any]:
    """Load a trusted local TraceWise model bundle."""
    return joblib.load(Path(path))
