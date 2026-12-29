from __future__ import annotations

import json
import platform
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn
from datasets import load_from_disk
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from backend.ml.common.evaluation import evaluate_predictions, save_bundle


ROOT = Path(__file__).resolve().parents[3]
SCAM_PATH = ROOT / "backend/datasets/text/scamshield"
SMS_PATH = ROOT / "backend/datasets/text/sms_spam_collection_verified.csv"
MODEL_PATH = ROOT / "backend/models/text/text_scam.joblib"
REPORT_PATH = ROOT / "backend/models/text/training_report.json"


def normalize_message(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(value)).casefold()).strip()


def _connected_groups(scams: pd.DataFrame, sms: pd.DataFrame) -> tuple[np.ndarray, set[str]]:
    """Union source split groups that share normalized texts across sources."""
    parent: dict[str, str] = {}

    def find(key: str) -> str:
        parent.setdefault(key, key)
        if parent[key] != key:
            parent[key] = find(parent[key])
        return parent[key]

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    text_group: dict[str, str] = {}
    for row in scams[["_norm", "split_group"]].itertuples(index=False, name=None):
        text, split_group = row
        key = "scam_group:" + str(split_group)
        find(key)
        if text in text_group:
            union(key, text_group[text])
        else:
            text_group[text] = key
    sms_group = "sms_collection"
    find(sms_group)
    for text in sms._norm:
        if text in text_group:
            union(sms_group, text_group[text])
    scam_groups = ["scam_group:" + str(x) for x in scams.split_group]
    groups = np.asarray([find(key) for key in scam_groups] + [find(sms_group)] * len(sms), dtype=object)
    forced_train = {find("scam_group:real_smishing_dataset"), find(sms_group)}
    return groups, forced_train


def _choose_group_subset(
    indices: np.ndarray, y: np.ndarray, groups: np.ndarray,
    target_fraction: float, seed: int,
) -> np.ndarray:
    """Choose a two-class group-disjoint subset close to size and class targets."""
    splitter = GroupShuffleSplit(n_splits=300, test_size=target_fraction, random_state=seed)
    overall_rate = float(y[indices].mean())
    options: list[tuple[float, np.ndarray]] = []
    for _, relative_subset in splitter.split(
        np.zeros(len(indices)), y[indices], groups[indices]
    ):
        subset = indices[relative_subset]
        if len(np.unique(y[subset])) != 2:
            continue
        score = abs(len(subset) / len(indices) - target_fraction)
        score += abs(float(y[subset].mean()) - overall_rate)
        options.append((score, subset))
    if not options:
        raise ValueError("Could not create a two-class group-preserving partition")
    return min(options, key=lambda item: item[0])[1]


def _group_partitions(y: np.ndarray, groups: np.ndarray, forced_train: set[str], seed: int):
    eligible = np.flatnonzero(~np.isin(groups, list(forced_train)))
    if len(eligible) < 10 or len(np.unique(y[eligible])) < 2:
        raise ValueError("Not enough non-forced groups with both classes for evaluation")
    test_idx = _choose_group_subset(eligible, y, groups, 0.15, seed)
    remaining = np.setdiff1d(eligible, test_idx, assume_unique=True)
    validation_idx = _choose_group_subset(remaining, y, groups, 0.1765, seed + 1)
    train_idx = np.setdiff1d(np.arange(len(y)), np.concatenate([validation_idx, test_idx]))
    partitions = [set(groups[idx]) for idx in (train_idx, validation_idx, test_idx)]
    if any(partitions[a] & partitions[b] for a, b in ((0, 1), (0, 2), (1, 2))):
        raise AssertionError("A leakage group crosses train, validation, and test")
    return train_idx, validation_idx, test_idx


def _pipeline(classifier):
    features = FeatureUnion([
        ("word_tfidf", TfidfVectorizer(
            analyzer="word", ngram_range=(1, 2), min_df=2, max_features=120_000,
            sublinear_tf=True, strip_accents="unicode", token_pattern=r"(?u)\b\w+\b",
            dtype=np.float32,
        )),
        ("char_tfidf", TfidfVectorizer(
            analyzer="char", ngram_range=(3, 5), min_df=2, max_features=160_000,
            sublinear_tf=True, strip_accents="unicode", dtype=np.float32,
        )),
    ])
    return Pipeline([("features", features), ("classifier", classifier)])


def _load_data(scam_path: str | Path, sms_path: str | Path):
    dataset = load_from_disk(str(scam_path))
    scams = pd.concat(
        [dataset[split].to_pandas().assign(source_split=split)
         for split in ("train", "validation", "test")], ignore_index=True
    )
    required = {"text", "is_scam", "split_group"}
    if not required.issubset(scams.columns):
        raise ValueError(f"ScamShield schema missing {sorted(required - set(scams.columns))}")
    scams = scams[["text", "is_scam", "split_group", "language", "source_dataset", "source_split"]].copy()
    scams["_norm"] = scams.text.map(normalize_message)
    sms = pd.read_csv(sms_path)
    if not {"message", "label"}.issubset(sms.columns):
        raise ValueError("Verified SMS CSV must contain label and message columns")
    sms["is_scam"] = sms.label.astype("string").str.casefold().map({"ham": 0, "spam": 1})
    if sms.is_scam.isna().any():
        raise ValueError("Unexpected SMS labels")
    sms = sms.rename(columns={"message": "text"})[["text", "is_scam"]].copy()
    sms["language"] = "SMS_collection"
    sms["source_dataset"] = "UCI_SMS_Spam_verified"
    sms["split_group"] = "sms_collection"
    sms["source_split"] = "supplemental_train_only"
    sms["_norm"] = sms.text.map(normalize_message)
    groups, forced = _connected_groups(scams, sms)
    combined = pd.concat([scams, sms], ignore_index=True)
    # Collapse exact normalized duplicates only after unioning their leakage groups.
    combined["_group"] = groups
    unique = combined.drop_duplicates("_norm", keep="first").reset_index(drop=True)
    return unique, forced


def train_text_model(
    scam_path: str | Path = SCAM_PATH,
    sms_path: str | Path = SMS_PATH,
    model_path: str | Path = MODEL_PATH,
    report_path: str | Path = REPORT_PATH,
    random_state: int = 42,
) -> dict[str, Any]:
    """Tune and train text-only models with source/text-group-aware evaluation."""
    started = time.perf_counter()
    combined, forced_train = _load_data(scam_path, sms_path)
    group_array = combined["_group"].to_numpy(dtype=object)
    y = combined.is_scam.to_numpy(dtype=np.int8)
    train_idx, validation_idx, test_idx = _group_partitions(y, group_array, forced_train, random_state)
    texts = combined.text.fillna("").astype(str).to_numpy()
    X_train, X_validation, X_test = texts[train_idx], texts[validation_idx], texts[test_idx]
    y_train, y_validation, y_test = y[train_idx], y[validation_idx], y[test_idx]

    # Fit preprocessing on training rows only; use that representation to tune on validation.
    feature_transformer = _pipeline(LogisticRegression()).named_steps["features"]
    X_train_features = feature_transformer.fit_transform(X_train, y_train)
    X_validation_features = feature_transformer.transform(X_validation)
    candidates = [
        ("LogisticRegression", 0.5, LogisticRegression(max_iter=1500, solver="liblinear", class_weight="balanced", C=0.5)),
        ("LogisticRegression", 2.0, LogisticRegression(max_iter=1500, solver="liblinear", class_weight="balanced", C=2.0)),
        ("LinearSVC", 0.5, LinearSVC(class_weight="balanced", dual="auto", random_state=random_state, C=0.5)),
        ("LinearSVC", 2.0, LinearSVC(class_weight="balanced", dual="auto", random_state=random_state, C=2.0)),
    ]
    tuning_rows = []
    for name, c_value, candidate in candidates:
        candidate.fit(X_train_features, y_train)
        val_scores = (candidate.predict_proba(X_validation_features)[:, 1]
                      if hasattr(candidate, "predict_proba") else candidate.decision_function(X_validation_features))
        tuning_rows.append({"classifier": name, "C": c_value,
                            "validation_average_precision": float(average_precision_score(y_validation, val_scores))})
    best_row = max(tuning_rows, key=lambda row: row["validation_average_precision"])
    estimator = next(candidate for name, c_value, candidate in candidates
                     if name == best_row["classifier"] and c_value == best_row["C"])
    # Refit the selected pipeline on train plus validation; keep final test untouched.
    X_fit = np.concatenate([X_train, X_validation])
    y_fit = np.concatenate([y_train, y_validation])
    model = _pipeline(estimator).fit(X_fit, y_fit)
    prediction = model.predict(X_test)
    scores = model.predict_proba(X_test)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(X_test)
    metrics = evaluate_predictions(y_test, prediction, scores)
    dummy = DummyClassifier(strategy="prior").fit(np.zeros((len(y_fit), 1)), y_fit)
    baseline = evaluate_predictions(y_test, dummy.predict(np.zeros((len(y_test), 1))))

    # Error slices use metadata only after predictions; metadata is never passed to the model.
    slices: dict[str, Any] = {}
    test_meta = combined.iloc[test_idx]
    for column in ("language", "source_dataset"):
        if column in test_meta:
            values = test_meta[column].fillna("unknown").astype(str).to_numpy()
            slices[column] = {}
            for value in sorted(set(values)):
                mask = values == value
                if mask.sum() >= 25:
                    slices[column][value] = evaluate_predictions(y_test[mask], prediction[mask])

    union = model.named_steps["features"]
    feature_names = np.concatenate([
        union.transformer_list[0][1].get_feature_names_out(),
        union.transformer_list[1][1].get_feature_names_out(),
    ])
    coef = np.asarray(model.named_steps["classifier"].coef_).ravel()
    top_scam = np.argsort(coef)[-30:][::-1]
    top_benign = np.argsort(coef)[:30]
    explanation = {
        "scam_associated_terms": [(str(feature_names[i]), float(coef[i])) for i in top_scam],
        "benign_associated_terms": [(str(feature_names[i]), float(coef[i])) for i in top_benign],
        "note": "Correlational token weights from this fitted model, not causal explanations.",
    }
    report = {
        "task": "ScamShield plus verified UCI SMS text-only binary detection",
        "dataset": {"scamshield_rows": 85680, "sms_rows": 5574, "deduplicated_normalized_rows": int(len(combined)),
                    "class_counts_after_deduplication": {str(k): int(v) for k, v in combined.is_scam.value_counts().items()},
                    "predictors": ["message text only"],
                    "excluded_from_predictors": ["id", "language", "source_dataset", "split_group", "annotation heads", "metadata"]},
        "split": {"strategy": "three-way group holdout; connected ScamShield split_group and normalized-text components stay together; SMS overlap component is training-only",
                  "random_state": random_state, "train_rows": int(len(train_idx)),
                  "final_fit_rows": int(len(train_idx) + len(validation_idx)),
                  "validation_rows": int(len(validation_idx)), "test_rows": int(len(test_idx)),
                  "train_positive_rate": float(y_fit.mean()), "validation_positive_rate": float(y_validation.mean()),
                  "test_positive_rate": float(y_test.mean()), "group_overlap": 0,
                  "forced_train_groups": len(forced_train),
                  "source_split_rows": {str(k): int(v) for k, v in combined.source_split.value_counts().items()}},
        "tuning": {"selection": "independent group-disjoint validation partition", "scoring": "average_precision",
                   "best_params": {"classifier": best_row["classifier"], "C": str(best_row["C"])},
                   "best_validation_average_precision": best_row["validation_average_precision"],
                   "candidates": tuning_rows},
        "held_out": metrics, "dummy_prior_baseline": baseline, "metadata_slices": slices,
        "explainability": explanation, "runtime_seconds": round(time.perf_counter() - started, 2),
        "versions": {"python": platform.python_version(), "scikit_learn": sklearn.__version__},
        "limitations": ["ScamShield split_group groups are source/template groups; the largest real source is kept in training.",
                        "Text labels and source annotations may not represent deployment prevalence.",
                        "Matched cross-source messages were grouped and exact normalized duplicates retained once."],
    }
    bundle = {"model_version": "text-v1", "model": model, "class_names": {"0": "benign", "1": "scam"},
              "target": "is_scam", "positive_label": "scam",
              "best_params": {"classifier": best_row["classifier"], "C": str(best_row["C"])},
              "metrics": metrics, "dataset": "ScamShield + verified UCI SMS", "feature_contract": "one message string"}
    saved = save_bundle(model_path, bundle)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["artifact_path"] = str(saved)
    return report


if __name__ == "__main__":
    print(json.dumps(train_text_model(), indent=2, ensure_ascii=False))
