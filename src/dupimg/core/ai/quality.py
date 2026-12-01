"""Per-photo quality measures: focus, exposure, aesthetics, faces and closed eyes."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import cache

import numpy as np
from PIL import Image

from . import models

_GRID = 4  # focus is measured per tile so a sharp subject on a soft background still counts
_MIN_FACE_WIDTH = 0.04  # ignore faces narrower than this share of the frame (crowds, posters)


def grey(image: Image.Image) -> np.ndarray:
    return np.asarray(image.convert("L"), dtype=np.float32)


def _laplacian_variance(pixels: np.ndarray) -> float:
    if pixels.shape[0] < 3 or pixels.shape[1] < 3:
        return 0.0
    centre = pixels[1:-1, 1:-1]
    lap = pixels[:-2, 1:-1] + pixels[2:, 1:-1] + pixels[1:-1, :-2] + pixels[1:-1, 2:] - 4 * centre
    return float(lap.var())


def sharpness(pixels: np.ndarray, boxes: list[tuple[int, int, int, int]] = ()) -> float:
    """Variance of the Laplacian: over the faces when there are any, else the sharpest tiles."""
    if boxes:
        return float(np.mean([_laplacian_variance(pixels[top:bottom, left:right]) for left, top, right, bottom in boxes]))
    height, width = pixels.shape
    tiles = [
        _laplacian_variance(pixels[row * height // _GRID : (row + 1) * height // _GRID, col * width // _GRID : (col + 1) * width // _GRID])
        for row in range(_GRID)
        for col in range(_GRID)
    ]
    return float(np.mean(sorted(tiles)[-3:]))


def exposure(pixels: np.ndarray) -> tuple[float, float]:
    """Share of blown-out highlights and of crushed shadows."""
    return float((pixels >= 250).mean()), float((pixels <= 5).mean())


@cache
def _aesthetic_head() -> tuple[np.ndarray, float]:
    weights = np.load(models.AESTHETIC_WEIGHTS)
    return weights[:-1], float(weights[-1])


def aesthetic(embeddings: np.ndarray) -> np.ndarray:
    """LAION aesthetic score (roughly 1-10) from L2-normalised CLIP embeddings."""
    weights, bias = _aesthetic_head()
    return embeddings @ weights + bias


@dataclass(frozen=True, slots=True)
class Faces:
    count: int
    eyes_closed: float  # worst face: 0 = wide open, 1 = shut
    boxes: list[tuple[int, int, int, int]]  # left, top, right, bottom in pixels


def _face_box(landmarks, width: int, height: int) -> tuple[int, int, int, int] | None:
    """Box around one face in pixels, clipped to the image; None if the face is too small to judge."""
    xs = [point.x for point in landmarks]
    ys = [point.y for point in landmarks]
    if max(xs) - min(xs) < _MIN_FACE_WIDTH:
        return None
    left, top = max(0, int(min(xs) * width)), max(0, int(min(ys) * height))
    right, bottom = min(width, int(max(xs) * width) + 1), min(height, int(max(ys) * height) + 1)
    if right - left < 3 or bottom - top < 3:
        return None
    return left, top, right, bottom


def _create_landmarker():
    from mediapipe.tasks.python import BaseOptions, vision

    options = vision.FaceLandmarkerOptions(
        # A buffer, not a path: MediaPipe cannot open non-ASCII paths on Windows.
        base_options=BaseOptions(model_asset_buffer=models.path(models.FACES).read_bytes()),
        num_faces=10,
        output_face_blendshapes=True,
    )
    return vision.FaceLandmarker.create_from_options(options)


class FaceFinder:
    """MediaPipe face landmarker with blendshapes. Not thread-safe: use from one thread."""

    def __init__(self) -> None:
        self._landmarker = None

    def find(self, image: Image.Image) -> Faces:
        os.environ.setdefault("GLOG_minloglevel", "2")  # MediaPipe logs every graph it builds
        import mediapipe as mp

        if self._landmarker is None:
            self._landmarker = _create_landmarker()
        rgb = np.ascontiguousarray(np.asarray(image.convert("RGB")))
        result = self._landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))

        width, height = image.size
        closed, boxes = [], []
        for landmarks, shapes in zip(result.face_landmarks, result.face_blendshapes):
            box = _face_box(landmarks, width, height)
            if box is None:
                continue
            blink = {shape.category_name: shape.score for shape in shapes}
            closed.append((blink.get("eyeBlinkLeft", 0.0) + blink.get("eyeBlinkRight", 0.0)) / 2)
            boxes.append(box)
        return Faces(len(boxes), max(closed, default=0.0), boxes)

    def close(self) -> None:
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None
