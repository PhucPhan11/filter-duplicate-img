"""Content hash (SHA-256) and perceptual hash (64-bit pHash) of image files.

Everything here is a top-level function so it can run in worker processes.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING

import imagehash
import rawpy
from PIL import Image, ImageOps

from .scanner import RAW_EXTENSIONS, ImageFile

if TYPE_CHECKING:
    from .ai.analysis import Analysis

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:  # HEIC support is optional
    pass

# JPEGs are decoded at reduced scale (never below this size) to keep hashing fast.
_DRAFT_SIZE = (512, 512)
_EXIF_ORIENTATION = 0x0112
_EXIF_IFD = 0x8769
_EXIF_DATETIME_ORIGINAL = 0x9003
_EXIF_DATETIME = 0x0132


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


def _raw_preview(source: str | io.BytesIO) -> tuple[io.BytesIO | Image.Image, tuple[int, int]]:
    """Return a RAW file's preview and its full upright (width, height).

    The embedded JPEG is used when there is one, since developing the sensor
    data is far slower. Its own EXIF tag carries the rotation.
    """
    with rawpy.imread(source) as raw:
        sizes = raw.sizes
        full_size = (sizes.height, sizes.width) if sizes.flip in (5, 6) else (sizes.width, sizes.height)
        try:
            thumb = raw.extract_thumb()
        except (rawpy.LibRawNoThumbnailError, rawpy.LibRawUnsupportedThumbnailError):
            return Image.fromarray(raw.postprocess(half_size=True)), full_size
        if thumb.format == rawpy.ThumbFormat.JPEG:
            return io.BytesIO(thumb.data), full_size
        return Image.fromarray(thumb.data), full_size


def _taken_at(exif: Image.Exif) -> float | None:
    """EXIF capture time as a local timestamp, or None."""
    value = exif.get_ifd(_EXIF_IFD).get(_EXIF_DATETIME_ORIGINAL) or exif.get(_EXIF_DATETIME)
    try:
        return datetime.strptime(str(value).strip(" \x00")[:19], "%Y:%m:%d %H:%M:%S").timestamp()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def load_upright(
    path: str | Path, data: bytes | None = None, min_size: tuple[int, int] = _DRAFT_SIZE
) -> tuple[Image.Image, int, int]:
    """Decode an image (from `data` if given) with EXIF rotation applied.

    Returns (image, width, height). The image may be smaller than the stated
    full size: JPEGs are decoded at reduced scale, though not below `min_size`.
    The EXIF capture time, when there is one, is in `image.info["taken_at"]`.
    """
    source: str | io.BytesIO | Image.Image = io.BytesIO(data) if data is not None else str(path)
    full_size = None
    if Path(path).suffix.lower() in RAW_EXTENSIONS:
        source, full_size = _raw_preview(source)
        if isinstance(source, Image.Image):
            return source, *full_size
    with Image.open(source) as img:
        width, height = img.size
        exif = img.getexif()
        if exif.get(_EXIF_ORIENTATION, 1) in (5, 6, 7, 8):
            width, height = height, width
        img.draft("RGB", min_size)
        upright = ImageOps.exif_transpose(img)
        upright.info["taken_at"] = _taken_at(exif)
    return upright, *(full_size or (width, height))


class UnsupportedForExport(Exception):
    """The image can be scanned but not re-saved with changes (e.g. an animation)."""


@dataclass(frozen=True, slots=True)
class FullImage:
    """A full-resolution upright image, with what is needed to save it again."""

    image: Image.Image
    format: str  # Pillow format name to save as
    exif: bytes | None  # orientation already reset, since the pixels are upright
    icc: bytes | None
    taken_at: float | None = None  # EXIF capture time, as a local timestamp


def load_full(path: str | Path) -> FullImage:
    """Decode an image at full resolution with EXIF rotation applied, for export.

    Unlike `load_upright`, nothing is shrunk. Camera RAW files are developed
    from the sensor data and come back as JPEG, since RAW cannot be written.
    """
    path = Path(path)
    if path.suffix.lower() in RAW_EXTENSIONS:
        with rawpy.imread(str(path)) as raw:
            return FullImage(Image.fromarray(raw.postprocess(use_camera_wb=True)), "JPEG", None, None)
    with Image.open(path) as img:
        if getattr(img, "n_frames", 1) > 1:
            raise UnsupportedForExport("animated images are not exported")
        source_format = img.format
        icc = img.info.get("icc_profile")
        taken_at = _taken_at(img.getexif())
        upright = ImageOps.exif_transpose(img)
        upright.load()
    exif = upright.getexif()
    exif.pop(_EXIF_ORIENTATION, None)
    return FullImage(upright, source_format, exif.tobytes() if exif else None, icc, taken_at)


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
