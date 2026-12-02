"""Find burst shots: photos taken seconds apart that show the same view, even when reframed.

pHash misses a re-shot that is shifted or zoomed a little. This compares each
photo's small greyscale thumbnail (`HashedImage.thumb`) with the previous few
shots, allowing for a small shift and zoom. No AI is needed.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image

from ..imaging.hashing import THUMB_SIZE, HashedImage

# Consecutive shots further apart than this (seconds) start a new burst.
BURST_GAP = 20.0
# Correlation two shots need to count as one view. Different scenes score about 0.3;
# different people in front of the same backdrop about 0.85, which the review sorts out.
MIN_SIMILARITY = 0.85
# A shot is compared with this many shots before it, so one blocked frame does not split a burst.
LOOKBACK = 3
# Groups joined by burst or AI scene links never span more than this many seconds.
SPAN_LIMIT = 120.0

_CENTRE = (60, 40)  # width, height of the middle part that is searched for in the other shot
_ZOOMS = (0.9, 1.0, 1.1)
_SHIFT_X = range(-12, 13, 2)
_SHIFT_Y = range(-8, 9, 2)

ScenePairs = list[tuple[Path, Path, float]]


def _pixels(thumb: bytes) -> np.ndarray:
    return np.frombuffer(thumb, dtype=np.uint8).reshape(THUMB_SIZE[1], THUMB_SIZE[0]).astype(np.float32)


def _normalised(values: np.ndarray) -> np.ndarray:
    """Subtract the mean and scale to unit length over the last two axes; flat areas become zero."""
    centred = values - values.mean(axis=(-2, -1), keepdims=True)
    length = np.sqrt((centred * centred).sum(axis=(-2, -1), keepdims=True))
    return np.divide(centred, length, out=np.zeros_like(centred), where=length > 1e-3)


class _Features:
    """One thumbnail prepared for comparison: its normalised centre, and every window of it
    that the other shot's centre may match (each shift at each zoom), with each window's
    spread. The centre has zero mean, so a window's correlation with it is its dot
    product divided by the window's spread; the windows need no normalising."""

    __slots__ = ("centre", "windows", "spread")

    def __init__(self, thumb: bytes) -> None:
        pixels = _pixels(thumb)
        width, height = THUMB_SIZE
        cw, ch = _CENTRE
        left, top = (width - cw) // 2, (height - ch) // 2
        self.centre = _normalised(pixels[top : top + ch, left : left + cw]).reshape(-1)
        windows = []
        for zoom in _ZOOMS:
            size = (round(width * zoom), round(height * zoom))
            scaled = np.asarray(Image.fromarray(pixels).resize(size, Image.Resampling.BILINEAR))
            every = sliding_window_view(scaled, (ch, cw))  # [y, x, ch, cw]
            mid_y, mid_x = (size[1] - ch) // 2, (size[0] - cw) // 2
            ys = [mid_y + dy for dy in _SHIFT_Y if 0 <= mid_y + dy < every.shape[0]]
            xs = [mid_x + dx for dx in _SHIFT_X if 0 <= mid_x + dx < every.shape[1]]
            windows.append(every[np.ix_(ys, xs)].reshape(-1, cw * ch))
        self.windows = np.concatenate(windows)
        sums = self.windows.sum(axis=1, dtype=np.float64)
        squares = np.einsum("ij,ij->i", self.windows, self.windows, dtype=np.float64)
        spread = np.sqrt(np.maximum(squares - sums * sums / (cw * ch), 0.0))
        # A flat window matches nothing: an infinite spread makes its correlation 0.
        self.spread = np.where(spread > 1e-3, spread, np.inf)

    def similarity(self, other: _Features) -> float:
        """Best correlation of either centre with the other's windows."""
        return float(max((other.windows @ self.centre / other.spread).max(), (self.windows @ other.centre / self.spread).max()))


def shift_similarity(a: bytes, b: bytes) -> float:
    """How alike two thumbnails are, from -1 to 1, allowing a small shift and zoom either way."""
    return _Features(a).similarity(_Features(b))


def burst_pairs(
    images: Sequence[HashedImage],
    gap: float = BURST_GAP,
    min_similarity: float = MIN_SIMILARITY,
    lookback: int = LOOKBACK,
    progress: Callable[[int, int], None] | None = None,
) -> ScenePairs:
    """Return (path, path, similarity) for shots of one view taken in a burst, earlier shot first.

    Photos are put in capture-time order. A run of shots each at most `gap` seconds
    after the last is one burst; each shot is compared with the `lookback` shots
    before it in its burst. Photos without a thumbnail are left out.
    `progress(done, total)` is called after each photo; it may raise to stop.
    """
    ordered = sorted((image for image in images if image.thumb), key=lambda image: (image.time, str(image.file.path)))
    pairs: ScenePairs = []
    run: list[tuple[HashedImage, _Features]] = []  # only the last `lookback` shots are kept
    for done, image in enumerate(ordered, 1):
        if progress:
            progress(done, len(ordered))
        if run and image.time - run[-1][0].time > gap:
            run = []
        features = _Features(image.thumb)
        for earlier, earlier_features in run:
            similarity = features.similarity(earlier_features)
            if similarity >= min_similarity:
                pairs.append((earlier.file.path, image.file.path, similarity))
        run = [*run, (image, features)][-lookback:] if lookback > 0 else []
    return pairs
