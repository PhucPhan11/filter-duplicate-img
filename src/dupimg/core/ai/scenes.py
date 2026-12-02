"""Find pairs of photos that show the same scene, from their CLIP embeddings."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np

from ..imaging.hashing import HashedImage
from .analyzer import embedding_matrix

# Loosest similarity the UI can ask for; pairs below it are never kept.
MIN_SIMILARITY = 0.80
# Photos further apart in time than this are different moments, however alike they look.
SCENE_WINDOW = 120.0
_MAX_NEIGHBOURS = 30
_BLOCK = 1024

ScenePairs = list[tuple[Path, Path, float]]


def scene_pairs(
    images: Sequence[HashedImage], min_similarity: float = MIN_SIMILARITY, window: float = SCENE_WINDOW
) -> ScenePairs:
    """Return (path, path, cosine similarity) for photos taken close together that look alike.

    Each photo keeps at most its closest few neighbours, so a folder of thousands of
    near-identical screenshots does not produce millions of pairs.
    """
    analysed = [image for image in images if image.analysis is not None]
    if len(analysed) < 2:
        return []
    vectors = embedding_matrix([image.analysis for image in analysed])
    times = np.array([image.analysis.taken_at for image in analysed])
    pairs: ScenePairs = []
    for start in range(0, len(analysed), _BLOCK):
        similarity = vectors[start : start + _BLOCK] @ vectors.T
        close_in_time = np.abs(times[start : start + _BLOCK, None] - times[None, :]) <= window
        similarity[~close_in_time] = -1.0
        for offset, row in enumerate(similarity):
            index = start + offset
            row[: index + 1] = -1.0  # each pair once, never with itself
            candidates = np.flatnonzero(row >= min_similarity)
            if len(candidates) > _MAX_NEIGHBOURS:
                candidates = candidates[np.argsort(row[candidates])[-_MAX_NEIGHBOURS:]]
            for other in candidates:
                pairs.append((analysed[index].file.path, analysed[other].file.path, float(row[other])))
    return pairs
