"""Decoding image files upright: small and fast for hashing and previews, or full size for export.

Every decode in the app goes through here, so HEIC, camera RAW and EXIF rotation
are handled the same way everywhere. Importing this module registers the HEIC opener.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import rawpy
from PIL import Image, ImageOps

from .scanner import RAW_EXTENSIONS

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
_EXIF_SUBSEC_ORIGINAL = 0x9291
_EXIF_SUBSEC = 0x9290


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
    """EXIF capture time as a local timestamp, or None. Keeps fractions of a second, so burst shots stay in order."""
    ifd = exif.get_ifd(_EXIF_IFD)
    value = ifd.get(_EXIF_DATETIME_ORIGINAL) or exif.get(_EXIF_DATETIME)
    try:
        seconds = datetime.strptime(str(value).strip(" \x00")[:19], "%Y:%m:%d %H:%M:%S").timestamp()
    except (TypeError, ValueError, OverflowError, OSError):
        return None
    return seconds + _fraction(ifd.get(_EXIF_SUBSEC_ORIGINAL) or ifd.get(_EXIF_SUBSEC))


def _fraction(subsec: object) -> float:
    """EXIF SubSecTime digits ("25" means 0.25 s) as a fraction of a second; 0 if unreadable."""
    digits = str(subsec or "").strip(" \x00")
    return int(digits) / 10 ** len(digits) if digits.isdigit() else 0.0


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
    A multi-picture JPEG (MPO) comes back as its main photo, to save as JPEG.
    """
    path = Path(path)
    if path.suffix.lower() in RAW_EXTENSIONS:
        with rawpy.imread(str(path)) as raw:
            return FullImage(Image.fromarray(raw.postprocess(use_camera_wb=True)), "JPEG", None, None)
    with Image.open(path) as img:
        source_format = img.format
        if source_format == "MPO":
            # A camera JPEG with extra pictures (usually a small preview) after
            # the photo. The open frame is the photo; save it as a plain JPEG.
            source_format = "JPEG"
        elif getattr(img, "n_frames", 1) > 1:
            raise UnsupportedForExport("animated images are not exported")
        icc = img.info.get("icc_profile")
        taken_at = _taken_at(img.getexif())
        upright = ImageOps.exif_transpose(img)
        upright.load()
    exif = upright.getexif()
    exif.pop(_EXIF_ORIENTATION, None)
    return FullImage(upright, source_format, exif.tobytes() if exif else None, icc, taken_at)
