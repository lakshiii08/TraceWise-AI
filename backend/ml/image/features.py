from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, ImageFilter
from skimage.feature import hog


HOG_SIZE = (64, 36)
COLOR_SIZE = (32, 18)
HOG_LENGTH = 756
FEATURE_NAMES = (
    [f"hog_{index:03d}" for index in range(HOG_LENGTH)]
    + [f"rgb_{channel}_hist_{index:02d}" for channel in ("r", "g", "b") for index in range(16)]
    + ["brightness_mean", "brightness_std", "edge_mean", "edge_std"]
)


def image_features(source: str | Path | bytes) -> np.ndarray:
    """Extract deterministic HOG, RGB histograms, and quality summaries."""
    if isinstance(source, bytes):
        handle = io.BytesIO(source)
    else:
        handle = source
    with Image.open(handle) as original:
        rgb = ImageOps.fit(original.convert("RGB"), COLOR_SIZE, method=Image.Resampling.LANCZOS)
        gray = ImageOps.fit(original.convert("L"), HOG_SIZE, method=Image.Resampling.LANCZOS)
        pixels = np.asarray(rgb, dtype=np.uint8)
        gray_array = np.asarray(gray, dtype=np.float32)
        descriptors = hog(
            gray_array,
            orientations=9,
            pixels_per_cell=(8, 8),
            cells_per_block=(2, 2),
            block_norm="L2-Hys",
            feature_vector=True,
        ).astype(np.float32)
        if descriptors.size != HOG_LENGTH:
            raise ValueError(f"Unexpected HOG feature width: {descriptors.size}")
        histograms = [
            np.histogram(pixels[:, :, channel], bins=16, range=(0, 256), density=True)[0]
            for channel in range(3)
        ]
        edges = np.asarray(gray.filter(ImageFilter.FIND_EDGES), dtype=np.float32)
        quality = np.asarray(
            [gray_array.mean() / 255.0, gray_array.std() / 255.0, edges.mean() / 255.0, edges.std() / 255.0],
            dtype=np.float32,
        )
        return np.concatenate([descriptors, *[x.astype(np.float32) for x in histograms], quality])
