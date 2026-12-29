from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from torch import nn


IMAGE_SIZE = (64, 36)


class ScreenshotCNN(nn.Module):
    """Compact CPU-friendly convolutional model for website screenshots."""

    def __init__(self, channels: tuple[int, ...] = (8, 16, 32), dropout: float = 0.25):
        super().__init__()
        blocks: list[nn.Module] = []
        incoming = 3
        for outgoing in channels:
            blocks.extend([
                nn.Conv2d(incoming, outgoing, kernel_size=3, padding=1, bias=False),
                nn.BatchNorm2d(outgoing),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(kernel_size=2),
            ])
            incoming = outgoing
        self.encoder = nn.Sequential(*blocks, nn.AdaptiveAvgPool2d((1, 1)))
        self.head = nn.Sequential(nn.Flatten(), nn.Dropout(dropout), nn.Linear(incoming, 1))

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.head(self.encoder(inputs)).squeeze(1)


def load_screenshot(path: str | Path) -> torch.Tensor:
    """Open one screenshot and return a normalized CHW tensor."""
    with Image.open(path) as image:
        resized = ImageOps.fit(
            image.convert("RGB"), IMAGE_SIZE, method=Image.Resampling.BILINEAR
        )
        array = np.asarray(resized, dtype=np.float32) / 255.0
    array = (array - 0.5) / 0.5
    return torch.from_numpy(np.transpose(array, (2, 0, 1)).copy())
