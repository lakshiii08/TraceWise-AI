from __future__ import annotations

import json
import platform
import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from datasets import load_from_disk
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from sklearn.linear_model import LogisticRegression

from backend.ml.common.evaluation import evaluate_predictions, save_bundle
from backend.ml.url.features import URLLexicalFeatures, FEATURE_NAMES


ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "backend/datasets/url/phiusiil"
MODEL_PATH = ROOT / "backend/models/url/url_threat.joblib"
REPORT_PATH = ROOT / "backend/models/url/training_report.json"


def _pipeline(classifier):
    features = FeatureUnion([
        ("url_char_tfidf", TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), min_df=3,
            max_features=120_000, sublinear_tf=True, strip_accents="unicode",
            dtype=np.float32,
        )),
        ("url_lexical", URLLexicalFeatures()),
    ])
    return Pipeline([("features", features), ("classifier", classifier)])


def train_url_model(
    data_path: str | Path = DATA_PATH,
    model_path: str | Path = MODEL_PATH,
    report_path: str | Path = REPORT_PATH,
    random_state: int = 42,
) -> dict[str, Any]:
    """Tune and fit URL-only models with fingerprint-grouped held-out evaluation."""
    started = time.perf_counter()
    data = load_from_disk(str(data_path))["train"]
    required = {"phiusiil_url", "label_str", "feature_fingerprint_sha256"}
    missing = required.difference(data.column_names)
    if missing:
        raise ValueError(f"PhiUSIIL schema missing columns: {sorted(missing)}")
    frame = data.to_pandas()[list(required)]
    frame = frame.dropna(subset=["phiusiil_url", "label_str", "feature_fingerprint_sha256"])
    frame = frame[frame.label_str.isin(["legitimate", "phishing"])].reset_index(drop=True)
    labels = frame.label_str.map({"legitimate": 0, "phishing": 1}).to_numpy(dtype=np.int8)
    groups = frame.feature_fingerprint_sha256.astype(str).to_numpy()
    texts = frame.phiusiil_url.astype(str).to_numpy()
    group_labels = frame.assign(_y=labels).groupby("feature_fingerprint_sha256")._y.nunique()
    if (group_labels > 1).any():
        raise ValueError("Feature-fingerprint groups contain conflicting labels; review before training")

    splitter = GroupShuffleSplit(n_splits=100, test_size=0.20, random_state=random_state)
    candidates = list(splitter.split(texts, labels, groups))
    train_idx, test_idx = min(
        candidates,
        key=lambda pair: abs(len(pair[1]) / len(labels) - 0.20)
        + abs(float(labels[pair[1]].mean()) - float(labels.mean())),
    )
    X_train, X_test = texts[train_idx], texts[test_idx]
    y_train, y_test = labels[train_idx], labels[test_idx]
    g_train = groups[train_idx]
    assert not (set(g_train) & set(groups[test_idx]))

    tune_split = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=random_state + 1)
    tune_idx, _ = next(tune_split.split(X_train, y_train, g_train))
    X_tune, y_tune, g_tune = X_train[tune_idx], y_train[tune_idx], g_train[tune_idx]
    cv = GroupKFold(n_splits=2)
    candidates = [
        {"classifier": [LogisticRegression(max_iter=1200, solver="liblinear", class_weight=None)], "classifier__C": [0.25, 1.0]},
        {"classifier": [LinearSVC(class_weight=None, dual="auto", random_state=random_state)], "classifier__C": [0.25, 1.0]},
    ]
    search = GridSearchCV(
        _pipeline(LogisticRegression()), candidates, scoring="average_precision",
        cv=cv, refit=False, n_jobs=1, verbose=1, return_train_score=False,
    )
    search.fit(X_tune, y_tune, groups=g_tune)
    best = search.best_params_
    estimator = best["classifier"]
    estimator.set_params(C=best["classifier__C"])
    model = _pipeline(estimator).fit(X_train, y_train)

    dummy = DummyClassifier(strategy="prior").fit(np.zeros((len(y_train), 1)), y_train)
    dummy_pred = dummy.predict(np.zeros((len(y_test), 1)))
    dummy_metrics = evaluate_predictions(y_test, dummy_pred)
    prediction = model.predict(X_test)
    scores = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X_test)
    metrics = evaluate_predictions(y_test, prediction, scores)

    # Coefficients expose the learned direction for both sparse linear baselines.
    feature_union = model.named_steps["features"]
    char_names = feature_union.transformer_list[0][1].get_feature_names_out()
    names = np.concatenate([char_names, FEATURE_NAMES])
    coef = np.asarray(model.named_steps["classifier"].coef_).ravel()
    order_pos = np.argsort(coef)[-25:][::-1]
    order_neg = np.argsort(coef)[:25]
    explanation = {
        "most_phishing_associated": [(str(names[i]), float(coef[i])) for i in order_pos],
        "most_legitimate_associated": [(str(names[i]), float(coef[i])) for i in order_neg],
        "note": "Linear association in this fitted corpus; not causal evidence.",
    }
    report = {
        "task": "PhiUSIIL binary URL threat classification",
        "dataset": {"path": str(Path(data_path)), "rows": int(len(frame)), "class_counts": frame.label_str.value_counts().to_dict(),
                    "group_column": "feature_fingerprint_sha256", "features": ["raw URL character n-grams", "derived URL lexical features"]},
        "split": {"strategy": "GroupShuffleSplit by feature fingerprint", "random_state": random_state,
                  "train_rows": int(len(train_idx)), "test_rows": int(len(test_idx)),
                  "group_overlap": 0, "train_positive_rate": float(y_train.mean()), "test_positive_rate": float(y_test.mean())},
        "tuning": {"cv": "2-fold GroupKFold on a group-preserving 30% tuning subset of training data",
                   "scoring": "average_precision", "best_params": {k: str(v) for k, v in best.items()},
                   "best_cv_average_precision": float(search.best_score_),
                   "candidates": [{"params": {k: str(v) for k, v in row.items()}, "average_precision": float(score)}
                                  for row, score in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"])]},
        "held_out": metrics, "dummy_prior_baseline": dummy_metrics, "explainability": explanation,
        "runtime_seconds": round(time.perf_counter() - started, 2),
        "versions": {"python": platform.python_version(), "scikit_learn": sklearn.__version__},
        "limitations": ["PhiUSIIL is one source; this score does not establish cross-source transfer.",
                        "The label represents source dataset labels, not a calibrated operational risk probability."],
    }
    bundle = {"model_version": "url-v1", "model": model, "class_names": {"0": "legitimate", "1": "phishing"},
              "target": "label_str", "positive_label": "phishing", "best_params": {k: str(v) for k, v in best.items()},
              "metrics": metrics, "dataset": "PhiUSIIL Cleaned", "feature_contract": "one raw URL string"}
    saved = save_bundle(model_path, bundle)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["artifact_path"] = str(saved)
    return report


if __name__ == "__main__":
    print(json.dumps(train_url_model(), indent=2, ensure_ascii=False))
