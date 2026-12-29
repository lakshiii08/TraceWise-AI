from __future__ import annotations

import copy
import hashlib
import json
import os
import platform
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn
import torch
from sklearn.dummy import DummyClassifier
from sklearn.metrics import average_precision_score
from sklearn.model_selection import GroupShuffleSplit
from torch import nn
from torch.utils.data import DataLoader, Dataset

from backend.ml.common.evaluation import evaluate_predictions, save_bundle
from backend.ml.image.cnn import IMAGE_SIZE, ScreenshotCNN, load_screenshot


ROOT = Path(__file__).resolve().parents[3]
IMAGE_ROOT = ROOT / "notebooks/images/zenodo_v2"
MODEL_PATH = ROOT / "backend/models/image/screenshot_phishing.joblib"
REPORT_PATH = ROOT / "backend/models/image/training_report.json"
CHECKPOINT_PATH = ROOT / "backend/models/image/cnn_checkpoint.pt"


class ScreenshotDataset(Dataset):
    """Lazy image reader; image pixels are loaded per batch, never retained corpus-wide."""

    def __init__(self, rows: list[tuple[Path, int]]):
        self.rows = rows

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, index: int):
        path, label = self.rows[index]
        return load_screenshot(path), torch.tensor(label, dtype=torch.float32)


def _scan_images(image_root: str | Path):
    root = Path(image_root)
    rows: list[tuple[Path, int, str]] = []
    class_counts: dict[str, int] = {}
    bad: list[tuple[str, str]] = []
    for class_name, label in (("legitimate", 0), ("phishing", 1)):
        folder = root / class_name
        if not folder.is_dir():
            raise FileNotFoundError(folder)
        files = sorted(path for path in folder.iterdir() if path.is_file())
        class_counts[class_name] = len(files)
        for index, path in enumerate(files, 1):
            try:
                digest = hashlib.sha256()
                with path.open("rb") as handle:
                    for block in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(block)
                rows.append((path, label, digest.hexdigest()))
            except Exception as exc:
                bad.append((str(path), type(exc).__name__))
            if index % 2500 == 0:
                print(f"{class_name}: hashed {index:,}/{len(files):,}", flush=True)
    return rows, class_counts, bad


def _choose_subset(y: np.ndarray, groups: np.ndarray, indices: np.ndarray,
                   fraction: float, seed: int) -> np.ndarray:
    splitter = GroupShuffleSplit(n_splits=200, test_size=fraction, random_state=seed)
    overall_rate = float(y[indices].mean())
    candidates: list[tuple[float, np.ndarray]] = []
    for _, rel in splitter.split(np.zeros(len(indices)), y[indices], groups[indices]):
        subset = indices[rel]
        if len(np.unique(y[subset])) < 2:
            continue
        score = abs(len(subset) / len(indices) - fraction)
        score += abs(float(y[subset].mean()) - overall_rate)
        candidates.append((score, subset))
    if not candidates:
        raise ValueError("Could not create a two-class duplicate-group partition")
    return min(candidates, key=lambda pair: pair[0])[1]


def _validation_scores(model, rows, batch_size: int, device: torch.device):
    loader = DataLoader(ScreenshotDataset(rows), batch_size=batch_size, shuffle=False, num_workers=0)
    model.eval()
    scores: list[np.ndarray] = []
    labels: list[np.ndarray] = []
    loss_total = 0.0
    count = 0
    criterion = nn.BCEWithLogitsLoss()
    with torch.inference_mode():
        for inputs, target in loader:
            inputs, target = inputs.to(device), target.to(device)
            logits = model(inputs)
            loss_total += float(criterion(logits, target)) * len(target)
            count += len(target)
            scores.append(torch.sigmoid(logits).cpu().numpy())
            labels.append(target.cpu().numpy())
    return np.concatenate(labels), np.concatenate(scores), loss_total / max(1, count)


def train_image_model(
    image_root: str | Path = IMAGE_ROOT,
    model_path: str | Path = MODEL_PATH,
    report_path: str | Path = REPORT_PATH,
    checkpoint_path: str | Path = CHECKPOINT_PATH,
    random_state: int = 42,
    epochs: int = 1,
    batch_size: int = 64,
    max_train_rows: int = 1000,
    max_validation_rows: int = 750,
    max_test_rows: int = 750,
) -> dict[str, Any]:
    """Train a streaming CNN with exact-file-hash-disjoint train/validation/test sets."""
    started = time.perf_counter()
    torch.manual_seed(random_state)
    np.random.seed(random_state)
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 2)))
    device = torch.device("cpu")

    raw_rows, class_counts, bad = _scan_images(image_root)
    paths = np.asarray([str(row[0]) for row in raw_rows], dtype=object)
    labels = np.asarray([row[1] for row in raw_rows], dtype=np.int8)
    hashes = np.asarray([row[2] for row in raw_rows], dtype=object)
    hash_labels = pd.DataFrame({"hash": hashes, "label": labels}).groupby("hash").label.nunique()
    conflicting_hashes = set(hash_labels[hash_labels > 1].index)
    keep = ~np.isin(hashes, list(conflicting_hashes))
    paths, labels, hashes = paths[keep], labels[keep], hashes[keep]

    all_idx = np.arange(len(labels))
    test_idx = _choose_subset(labels, hashes, all_idx, 0.20, random_state)
    remaining = np.setdiff1d(all_idx, test_idx, assume_unique=True)
    validation_idx = _choose_subset(labels, hashes, remaining, 0.1875, random_state + 1)
    train_idx = np.setdiff1d(remaining, validation_idx, assume_unique=True)
    training_pool_rows = int(len(train_idx))
    if max_train_rows > 0 and len(train_idx) > max_train_rows:
        train_idx = _choose_subset(
            labels, hashes, train_idx, max_train_rows / len(train_idx), random_state + 2
        )
    validation_pool_rows = int(len(validation_idx))
    if max_validation_rows > 0 and len(validation_idx) > max_validation_rows:
        validation_idx = _choose_subset(
            labels, hashes, validation_idx, max_validation_rows / len(validation_idx), random_state + 3
        )
    test_pool_rows = int(len(test_idx))
    if max_test_rows > 0 and len(test_idx) > max_test_rows:
        test_idx = _choose_subset(
            labels, hashes, test_idx, max_test_rows / len(test_idx), random_state + 4
        )
    train_groups, validation_groups, test_groups = (
        set(hashes[idx]) for idx in (train_idx, validation_idx, test_idx)
    )
    overlaps = {
        "train_validation": len(train_groups & validation_groups),
        "train_test": len(train_groups & test_groups),
        "validation_test": len(validation_groups & test_groups),
    }
    if any(overlaps.values()):
        raise AssertionError(f"Exact screenshot hash leaked across split: {overlaps}")

    train_rows = [(Path(paths[i]), int(labels[i])) for i in train_idx]
    validation_rows = [(Path(paths[i]), int(labels[i])) for i in validation_idx]
    test_rows = [(Path(paths[i]), int(labels[i])) for i in test_idx]
    fingerprint = hashlib.sha256("\n".join(
        f"{digest}:{int(label)}" for digest, label in zip(hashes, labels)
    ).encode("utf-8")).hexdigest()
    split_fingerprint = hashlib.sha256(
        f"{fingerprint}|{train_idx.tolist()}|{validation_idx.tolist()}|{test_idx.tolist()}".encode("utf-8")
    ).hexdigest()
    model_config = {"channels": [8, 16, 32], "dropout": 0.25, "input_size_wh": list(IMAGE_SIZE)}
    model = ScreenshotCNN(tuple(model_config["channels"]), model_config["dropout"]).to(device)
    positive_weight = torch.tensor(
        [float((labels[train_idx] == 0).sum() / max(1, (labels[train_idx] == 1).sum()))],
        dtype=torch.float32,
        device=device,
    )
    criterion = nn.BCEWithLogitsLoss(pos_weight=positive_weight)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    checkpoint = Path(checkpoint_path)
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    start_epoch = 0
    best_ap = -1.0
    best_state = None
    history: list[dict[str, float]] = []
    if checkpoint.is_file():
        try:
            state = torch.load(checkpoint, map_location="cpu", weights_only=False)
            if state.get("dataset_fingerprint") == split_fingerprint and state.get("model_config") == model_config:
                model.load_state_dict(state["model_state"])
                optimizer.load_state_dict(state["optimizer_state"])
                start_epoch = int(state["completed_epochs"])
                best_ap = float(state["best_validation_average_precision"])
                best_state = state.get("best_model_state")
                history = state.get("history", [])
                print(f"Resuming image CNN from completed epoch {start_epoch}", flush=True)
        except (OSError, ValueError, KeyError, RuntimeError):
            print("Ignoring unreadable or incompatible CNN checkpoint", flush=True)

    for epoch in range(start_epoch, epochs):
        model.train()
        generator = torch.Generator().manual_seed(random_state + epoch)
        loader = DataLoader(
            ScreenshotDataset(train_rows), batch_size=batch_size, shuffle=True,
            num_workers=0, generator=generator,
        )
        total_loss = 0.0
        total_rows = 0
        for inputs, target in loader:
            inputs, target = inputs.to(device), target.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = criterion(logits, target)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.detach()) * len(target)
            total_rows += len(target)
        validation_y, validation_score, validation_loss = _validation_scores(
            model, validation_rows, batch_size, device
        )
        validation_ap = float(average_precision_score(validation_y, validation_score))
        history.append({"epoch": float(epoch + 1), "train_loss": total_loss / max(1, total_rows),
                        "validation_loss": validation_loss, "validation_average_precision": validation_ap})
        if validation_ap > best_ap or best_state is None:
            best_ap = validation_ap
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        temporary = checkpoint.with_suffix(checkpoint.suffix + ".tmp")
        torch.save({
            "dataset_fingerprint": split_fingerprint, "model_config": model_config,
            "completed_epochs": epoch + 1, "model_state": model.state_dict(),
            "optimizer_state": optimizer.state_dict(),
            "best_validation_average_precision": best_ap,
            "best_model_state": best_state, "history": history,
        }, temporary)
        temporary.replace(checkpoint)
        print(f"epoch {epoch + 1}/{epochs}: train_loss={history[-1]['train_loss']:.4f} "
              f"val_loss={validation_loss:.4f} val_ap={validation_ap:.4f}", flush=True)

    if best_state is None:
        raise RuntimeError("CNN training did not produce a model state")
    model.load_state_dict(best_state)
    test_y, test_score, test_loss = _validation_scores(model, test_rows, batch_size, device)
    prediction = (test_score >= 0.5).astype(np.int8)
    metrics = evaluate_predictions(test_y.astype(np.int8), prediction, test_score)
    dummy = DummyClassifier(strategy="prior").fit(np.zeros((len(train_idx), 1)), labels[train_idx])
    baseline = evaluate_predictions(labels[test_idx], dummy.predict(np.zeros((len(test_idx), 1))))
    group_count = int(pd.Series(hashes).nunique())
    duplicate_extra = int(len(hashes) - group_count)
    report = {
        "task": "Zenodo Websites V2 screenshot phishing classification",
        "dataset": {
            "class_counts_on_disk": class_counts, "hash_scanned_rows": int(len(raw_rows)),
            "file_read_errors": int(len(bad)), "file_read_error_examples": bad[:10],
            "cross_class_identical_groups_excluded": int(len(conflicting_hashes)),
            "ambiguous_rows_excluded": int((~keep).sum()), "rows_used": int(len(labels)),
            "exact_hash_group_count": group_count, "extra_duplicate_copies": duplicate_extra,
            "image_root": str(Path(image_root)), "input_size_wh": list(IMAGE_SIZE),
            "normalization": "RGB values scaled to [-1, 1] after aspect-preserving center crop",
            "filenames_and_paths_used_as_predictors": False,
        },
        "split": {
            "strategy": "three-way GroupShuffleSplit by SHA-256; conflicting cross-class byte-identical groups excluded",
            "random_state": random_state, "train_rows": int(len(train_idx)),
            "training_pool_rows": training_pool_rows,
            "training_rows_capped": bool(len(train_idx) < training_pool_rows),
            "validation_pool_rows": validation_pool_rows,
            "validation_rows_sampled": bool(len(validation_idx) < validation_pool_rows),
            "test_pool_rows": test_pool_rows,
            "test_rows_sampled": bool(len(test_idx) < test_pool_rows),
            "validation_rows": int(len(validation_idx)), "test_rows": int(len(test_idx)),
            "train_groups": len(train_groups), "validation_groups": len(validation_groups),
            "test_groups": len(test_groups), "group_overlap": overlaps,
            "train_phishing_rate": float(labels[train_idx].mean()),
            "validation_phishing_rate": float(labels[validation_idx].mean()),
            "test_phishing_rate": float(labels[test_idx].mean()),
        },
        "model": {"architecture": "three-block convolutional neural network", **model_config,
                  "epochs_requested": int(epochs), "epochs_completed": int(len(history)),
                  "batch_size": int(batch_size), "max_train_rows": int(max_train_rows),
                  "max_validation_rows": int(max_validation_rows), "max_test_rows": int(max_test_rows),
                  "device": str(device), "history": history},
        "held_out": metrics, "test_loss": float(test_loss), "dummy_prior_baseline": baseline,
        "runtime_seconds": round(time.perf_counter() - started, 2),
        "versions": {"python": platform.python_version(), "scikit_learn": sklearn.__version__,
                     "torch": torch.__version__},
        "limitations": [
            "The CNN was trained on one screenshot source; external-site generalization is unverified.",
            "Exact file duplicates are group-disjoint; visually similar or same-site screenshots can still cross splits.",
            "No transfer learning was attempted because this local run is CPU-only.",
        ],
    }
    bundle = {
        "model_version": "image-cnn-v1", "model_state": best_state,
        "model_config": model_config, "class_names": {"0": "legitimate", "1": "phishing"},
        "target": "folder class", "positive_label": "phishing", "metrics": metrics,
        "dataset": "Zenodo Websites V2",
        "preprocessing": {"input_size_wh": list(IMAGE_SIZE), "mode": "RGB",
                          "scale": "[0,1] then normalize by mean=0.5, std=0.5",
                          "crop": "Pillow ImageOps.fit center crop, bilinear"},
        "feature_contract": "one image path",
    }
    saved = save_bundle(model_path, bundle)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report["artifact_path"] = str(saved)
    report["checkpoint_path"] = str(checkpoint)
    return report


if __name__ == "__main__":
    print(json.dumps(train_image_model(), indent=2, ensure_ascii=False))
