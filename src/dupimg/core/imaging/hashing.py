"""Content hash (SHA-256) and perceptual hash (64-bit pHash) of image files.

Everything here is a top-level function so it can run in worker processes.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import imagehash
from PIL import Image

from .decode import load_upright
from .scanner import ImageFile

if TYPE_CHECKING:
    from ..ai.analysis import Analysis


@dataclass(frozen=True, slots=True)
class HashedImage:
    file: ImageFile
    sha256: str | None  # only computed when another file has the same size
    phash: int
    width: int
    height: int
    analysis: Analysis | None = None  # only after an AI pass
    taken_at: float | None = None  # EXIF capture time, if the file has one
    thumb: bytes | None = field(default=None, compare=False, repr=False)  # THUMB_SIZE greyscale pixels

    @property
    def pixels(self) -> int:
        return self.width * self.height

    @property
    def time(self) -> float:
        """When the photo was taken: the EXIF capture time, else the file's modification time."""
        if self.taken_at is not None:
            return self.taken_at
        if self.analysis is not None:  # the AI pass records the same time
            return self.analysis.taken_at
        return self.file.mtime_ns / 1e9


# Width and height of the greyscale thumbnail kept for matching burst shots (core.dedupe.bursts).
THUMB_SIZE = (96, 64)


def perceptual_hash(path: str | Path, data: bytes | None = None) -> tuple[int, int, int]:
    """Return (phash, width, height) with EXIF rotation applied."""
    return _describe(path, data)[:3]


def _describe(path: str | Path, data: bytes | None = None) -> tuple[int, int, int, float | None, bytes]:
    """Return (phash, width, height, taken_at, thumb) from one decode."""
    upright, width, height = load_upright(path, data)
    return int(str(imagehash.phash(upright)), 16), width, height, upright.info.get("taken_at"), grey_thumbnail(upright)


def grey_thumbnail(image: Image.Image) -> bytes:
    """The picture squeezed to THUMB_SIZE greyscale pixels, one byte each."""
    return image.convert("L").resize(THUMB_SIZE, Image.Resampling.BILINEAR).tobytes()


# (path, sha256, phash, width, height, taken_at, thumb, error)
HashResult = tuple[str, str | None, int, int, int, float | None, bytes | None, str | None]


def hash_file(path: str, need_sha: bool) -> HashResult:
    """Hash one file. Never raises: failures come back in the error slot."""
    try:
        if need_sha:
            data = Path(path).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
        else:
            data, sha = None, None
        return path, sha, *_describe(path, data), None
    except Exception as exc:  # corrupt or unsupported files must not stop a scan
        return path, None, 0, 0, 0, None, None, f"{type(exc).__name__}: {exc}"
