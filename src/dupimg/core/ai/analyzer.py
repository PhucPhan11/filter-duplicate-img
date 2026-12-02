"""Run the AI pass over hashed images: decode, embed, score, find faces."""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from ..imaging.decode import load_upright
from ..imaging.hashing import HashedImage
from . import faces_installed
from .analysis import Analysis
from .embedding import Embedder
from .quality import FaceFinder, aesthetic, exposure, grey, sharpness

# Photos are judged at this size: big enough for faces in a group shot, small enough to be quick.
ANALYSIS_SIZE = (1024, 1024)
_BATCH = 16
_DECODE_THREADS = 4
_BATCHES_AHEAD = 1  # decoded photos are large, so only a few may wait for the models

Progress = Callable[[int, int], None]  # done, total


def _decode(image: HashedImage) -> tuple[Image.Image | None, float]:
    try:
        upright, _width, _height = load_upright(image.file.path, min_size=ANALYSIS_SIZE)
        taken_at = upright.info.get("taken_at")
        upright = upright.convert("RGB")
        upright.thumbnail(ANALYSIS_SIZE)
    except Exception:  # unreadable files simply get no analysis
        return None, 0.0
    return upright, taken_at or image.file.mtime_ns / 1e9


def _batches(images: Sequence[HashedImage]) -> Iterator[list[tuple[HashedImage, Image.Image | None, float]]]:
    # Pillow releases the GIL while decoding, so threads overlap decoding with inference.
    with ThreadPoolExecutor(_DECODE_THREADS) as pool:
        waiting = deque()
        for start in range(0, len(images), _BATCH):
            waiting.append([(image, pool.submit(_decode, image)) for image in images[start : start + _BATCH]])
            if len(waiting) > _BATCHES_AHEAD:
                yield [(image, *decoding.result()) for image, decoding in waiting.popleft()]
        while waiting:
            yield [(image, *decoding.result()) for image, decoding in waiting.popleft()]


def _analyze_one(
    picture: Image.Image, taken_at: float, embedding: np.ndarray, score: float, finder: FaceFinder | None
) -> Analysis:
    pixels = grey(picture)
    faces = finder.find(picture) if finder else None
    highlights, shadows = exposure(pixels)
    return Analysis(
        embedding=embedding.astype("<f2").tobytes(),
        sharpness=sharpness(pixels, faces.boxes if faces else []),
        highlights=highlights,
        shadows=shadows,
        aesthetic=float(score),
        faces=faces.count if faces else 0,
        eyes_closed=faces.eyes_closed if faces else 0.0,
        taken_at=taken_at,
    )


def analyze_images(
    images: Sequence[HashedImage],
    progress: Progress | None = None,
    cancel: Callable[[], bool] | None = None,
    on_result: Callable[[HashedImage, Analysis], None] | None = None,
) -> dict[Path, Analysis]:
    """Analyse each image in this process. Files that cannot be decoded are left out.

    `cancel` is polled between batches; when it turns true this returns what it has.
    """
    embedder = Embedder()
    finder = FaceFinder() if faces_installed() else None
    results: dict[Path, Analysis] = {}
    done = 0
    try:
        for batch in _batches(images):
            if cancel and cancel():
                break
            decoded = [(image, picture, taken_at) for image, picture, taken_at in batch if picture is not None]
            embeddings = embedder.embed([picture for _image, picture, _taken in decoded])
            scores = aesthetic(embeddings)
            for (image, picture, taken_at), embedding, score in zip(decoded, embeddings, scores):
                analysis = _analyze_one(picture, taken_at, embedding, score, finder)
                results[image.file.path] = analysis
                if on_result:
                    on_result(image, analysis)
            done += len(batch)
            if progress:
                progress(done, len(images))
    finally:
        if finder:
            finder.close()
    return results


def embedding_matrix(analyses: Sequence[Analysis]) -> np.ndarray:
    return np.frombuffer(b"".join(analysis.embedding for analysis in analyses), dtype="<f2").reshape(len(analyses), -1).astype(np.float32)
