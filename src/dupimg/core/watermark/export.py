"""Choosing the images to mark, and writing the marked copies. Originals are never changed."""

from __future__ import annotations

import io
import os
import sys
from collections.abc import Callable, Iterable
from concurrent.futures import Future, ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ..imaging.decode import load_full
from ..imaging.scanner import IMAGE_EXTENSIONS, ImageFile, Skipped, file_problem, scan
from .naming import output_suffix, render_name, taken_or_modified, template_problem
from .render import Watermarker, load_logo
from .settings import WatermarkSettings, settings_problem

# Formats whose save() takes a quality setting.
_QUALITY_FORMATS = {"JPEG", "WEBP", "HEIF"}

# Up to this many photos are exported in this process: starting worker processes takes a moment.
_INLINE_LIMIT = 4
_WORKERS: int | None = None  # None: one per CPU core, less one
# Windows cannot wait on more worker processes than this; ProcessPoolExecutor refuses to try.
_WINDOWS_MAX_WORKERS = 61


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


@dataclass(frozen=True, slots=True)
class _Rendered:
    data: bytes  # the encoded copy
    taken_at: float | None  # EXIF capture time, for {date} and {time}


def _render(path: Path, marker: Watermarker) -> _Rendered:
    """Decode, mark and encode one photo in memory. Nothing is written."""
    full = load_full(path)
    marked = marker.apply(full.image)
    options: dict = {"format": full.format}
    if full.exif:
        options["exif"] = full.exif
    if full.icc:
        options["icc_profile"] = full.icc
    if full.format in _QUALITY_FORMATS:
        options["quality"] = marker.settings.jpeg_quality
    buffer = io.BytesIO()
    marked.save(buffer, **options)
    return _Rendered(buffer.getvalue(), full.taken_at)


def _write(rendered: _Rendered, file: ImageFile, out_dir: Path, settings: WatermarkSettings, number: int, highest: int) -> Path:
    """Write the copy under a name that is not taken yet. Only ever called from the exporting process."""
    when = taken_or_modified(rendered.taken_at, file.path)
    target = _target(out_dir, file.path, render_name(settings.name_template, file.path, number, highest, when))
    try:
        with target.open("xb") as handle:  # "x": never replace a file, even one created a moment ago
            handle.write(rendered.data)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target


# --- rendering in worker processes -------------------------------------------------

_worker_marker: Watermarker | None = None  # one per worker process, so the logo is sized once


def _start_worker(settings: WatermarkSettings) -> None:
    global _worker_marker
    _worker_marker = Watermarker(settings, load_logo(settings.logo_path) if settings.draws_logo else None)


def _render_in_worker(path: str) -> _Rendered:
    assert _worker_marker is not None
    return _render(Path(path), _worker_marker)


class _Pool:
    """Renders the files in worker processes, a few ahead of the one being written."""

    def __init__(self, files: list[ImageFile], settings: WatermarkSettings) -> None:
        workers = _WORKERS or max(1, (os.cpu_count() or 2) - 1)
        if sys.platform == "win32":
            workers = min(workers, _WINDOWS_MAX_WORKERS)
        workers = min(workers, len(files))
        self._files = files
        self._ahead = 2 * workers  # bounds the memory held by finished copies
        self._futures: dict[int, Future[_Rendered]] = {}
        self._next = 0
        self._pool = ProcessPoolExecutor(workers, initializer=_start_worker, initargs=(settings,))

    def render(self, index: int) -> _Rendered:
        while self._next < len(self._files) and self._next < index + self._ahead:
            self._futures[self._next] = self._pool.submit(_render_in_worker, str(self._files[self._next].path))
            self._next += 1
        return self._futures.pop(index).result()

    def close(self) -> None:
        self._pool.shutdown(wait=True, cancel_futures=True)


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
    More than `_INLINE_LIMIT` photos are decoded, marked and encoded in worker processes;
    the copies are still named and written here, one at a time and in list order.
    Raises OSError if `out_dir` cannot be created, or the logo cannot be read,
    and ValueError if the settings or the name template are not usable.
    """
    if problem := settings_problem(settings) or template_problem(settings.name_template):
        raise ValueError(problem)
    files = list(files)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    marker = Watermarker(settings, load_logo(settings.logo_path) if settings.draws_logo else None)
    pool = _Pool(files, settings) if len(files) > _INLINE_LIMIT else None
    result = ExportResult()
    highest = settings.sequence_start + len(files) - 1  # sets the width of {n}
    try:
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
                rendered = pool.render(done) if pool else _render(path, marker)
                result.written.append((path, _write(rendered, file, out_dir, settings, settings.sequence_start + done, highest)))
            except Exception as exc:  # one unreadable or unwritable photo must not stop the export
                result.failed.append((path, f"{type(exc).__name__}: {exc}"))
        else:
            if progress:
                progress(len(files), len(files))
    finally:
        if pool:
            pool.close()
    return result
