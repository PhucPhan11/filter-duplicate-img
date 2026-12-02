"""Choosing the images to mark, and writing the marked copies. Originals are never changed."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from ..imaging.decode import load_full
from ..imaging.scanner import IMAGE_EXTENSIONS, ImageFile, Skipped, file_problem, scan
from .naming import output_suffix, render_name, taken_or_modified, template_problem
from .render import apply_watermark, load_logo
from .settings import WatermarkSettings, settings_problem

# Formats whose save() takes a quality setting.
_QUALITY_FORMATS = {"JPEG", "WEBP", "HEIF"}


@dataclass(slots=True)
class ExportResult:
    written: list[tuple[Path, Path]] = field(default_factory=list)  # (source, new file)
    failed: list[tuple[Path, str]] = field(default_factory=list)
    cancelled: bool = False


def collect_images(paths: Iterable[str | Path]) -> tuple[list[ImageFile], Skipped]:
    """The image files in `paths`, as they are now: folders are searched with their subfolders.

    Order is kept and each file appears once. Paths that are not images, or cannot be read, are skipped.
    """
    found: list[ImageFile] = []
    skipped: Skipped = []
    seen: set[str] = set()

    def add(file: ImageFile) -> None:
        key = os.path.normcase(file.path.resolve())
        if key not in seen:
            seen.add(key)
            found.append(file)

    for path in map(Path, paths):
        if path.is_dir():
            for file in scan([path], skipped):
                add(file)
        elif path.suffix.lower() not in IMAGE_EXTENSIONS:
            skipped.append((path, "not an image file"))
        else:
            try:
                stat = path.stat()
            except OSError as exc:
                skipped.append((path, exc.strerror or str(exc)))
                continue
            add(ImageFile(path, stat.st_size, stat.st_mtime_ns))
    return found, skipped


def _target(out_dir: Path, source: Path, stem: str) -> Path:
    """A path in `out_dir` named `stem` that does not exist yet."""
    suffix = output_suffix(source)
    candidate = out_dir / f"{stem}{suffix}"
    number = 2
    while candidate.exists():
        candidate = out_dir / f"{stem} ({number}){suffix}"
        number += 1
    return candidate


def _export_one(
    file: ImageFile, out_dir: Path, settings: WatermarkSettings, logo: Image.Image | None, number: int, highest: int
) -> Path:
    full = load_full(file.path)
    marked = apply_watermark(full.image, settings, logo)
    options: dict = {"format": full.format}
    if full.exif:
        options["exif"] = full.exif
    if full.icc:
        options["icc_profile"] = full.icc
    if full.format in _QUALITY_FORMATS:
        options["quality"] = settings.jpeg_quality
    stem = render_name(settings.name_template, file.path, number, highest, taken_or_modified(full.taken_at, file.path))
    target = _target(out_dir, file.path, stem)
    try:
        with target.open("xb") as handle:  # "x": never replace a file, even one created a moment ago
            marked.save(handle, **options)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target


def export_watermarked(
    files: Iterable[ImageFile],
    out_dir: str | Path,
    settings: WatermarkSettings,
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> ExportResult:
    """Write a watermarked copy of each image to `out_dir`, keeping its format and size.

    Copies are named by `settings.name_template`; {n} counts from `sequence_start` in list order.
    Existing files are never overwritten: a name already taken gets " (2)", " (3)"…
    A file whose size or mtime differs from `files` (it changed since it was listed) is not exported.
    One failure never stops the rest.
    Raises OSError if `out_dir` cannot be created, or the logo cannot be read,
    and ValueError if the settings or the name template are not usable.
    """
    if problem := settings_problem(settings) or template_problem(settings.name_template):
        raise ValueError(problem)
    files = list(files)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logo = load_logo(settings.logo_path) if settings.draws_logo else None
    result = ExportResult()
    highest = settings.sequence_start + len(files) - 1  # sets the width of {n}
    for done, file in enumerate(files):
        if cancelled and cancelled():
            result.cancelled = True
            break
        if progress:
            progress(done, len(files))
        path = file.path
        if problem := file_problem(file):
            result.failed.append((path, problem))
            continue
        try:
            number = settings.sequence_start + done
            result.written.append((path, _export_one(file, out_dir, settings, logo, number, highest)))
        except Exception as exc:  # one unreadable or unwritable photo must not stop the export
            result.failed.append((path, f"{type(exc).__name__}: {exc}"))
    else:
        if progress:
            progress(len(files), len(files))
    return result
