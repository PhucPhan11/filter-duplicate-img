"""CLIP ViT-B/32 image embeddings through ONNX Runtime."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import onnxruntime as ort
from PIL import Image

from . import models

_SIZE = 224
_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
_STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)
DIMENSIONS = 512


def preprocess(image: Image.Image) -> np.ndarray:
    """Resize the short side to 224, centre-crop and normalise as CLIP was trained."""
    image = image.convert("RGB")
    width, height = image.size
    scale = _SIZE / min(width, height)
    resized = image.resize((max(_SIZE, round(width * scale)), max(_SIZE, round(height * scale))), Image.Resampling.BICUBIC)
    left = (resized.width - _SIZE) // 2
    top = (resized.height - _SIZE) // 2
    crop = resized.crop((left, top, left + _SIZE, top + _SIZE))
    pixels = (np.asarray(crop, dtype=np.float32) / 255.0 - _MEAN) / _STD
    return pixels.transpose(2, 0, 1)


class Embedder:
    """Holds one inference session; ONNX Runtime spreads each image over all cores itself."""

    def __init__(self) -> None:
        self._session: ort.InferenceSession | None = None

    def embed(self, images: Sequence[Image.Image]) -> np.ndarray:
        """Return L2-normalised float32 embeddings, one row per image.

        Images go through the model one at a time. It is dynamically quantised: it
        rounds by the range of its whole input, so in a batch each image would
        change the results of the others.
        """
        if not images:
            return np.zeros((0, DIMENSIONS), dtype=np.float32)
        if self._session is None:
            self._session = ort.InferenceSession(str(models.path(models.CLIP)), providers=["CPUExecutionProvider"])
        rows = [self._session.run(["image_embeds"], {"pixel_values": preprocess(image)[None]})[0] for image in images]
        embeds = np.concatenate(rows)
        return embeds / np.linalg.norm(embeds, axis=1, keepdims=True).clip(1e-12)
