"""Content hash (SHA-256) and perceptual hash (64-bit pHash) of image files.

Everything here is a top-level function so it can run in worker processes.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import imagehash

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

    @property
    def pixels(self) -> int:
        return self.width * self.height


def perceptual_hash(path: str | Path, data: bytes | None = None) -> tuple[int, int, int]:
    """Return (phash, width, height) with EXIF rotation applied."""
    upright, width, height = load_upright(path, data)
    return int(str(imagehash.phash(upright)), 16), width, height


# (path, sha256, phash, width, height, error)
HashResult = tuple[str, str | None, int, int, int, str | None]


def hash_file(path: str, need_sha: bool) -> HashResult:
    """Hash one file. Never raises: failures come back in the error slot."""
    try:
        if need_sha:
            data = Path(path).read_bytes()
            sha = hashlib.sha256(data).hexdigest()
            phash, width, height = perceptual_hash(path, data)
        else:
            sha = None
            phash, width, height = perceptual_hash(path)
        return path, sha, phash, width, height, None
    except Exception as exc:  # corrupt or unsupported files must not stop a scan
        return path, None, 0, 0, 0, f"{type(exc).__name__}: {exc}"
