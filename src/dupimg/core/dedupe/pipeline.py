"""Scan folders and hash every image, using the cache and worker processes."""

from __future__ import annotations

import os
import sys
from collections import Counter
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING

from .bursts import burst_pairs
from .cache import HashCache
from .grouping import ScenePair
from ..imaging.hashing import HashedImage, HashResult, hash_file
from ..imaging.scanner import ImageFile, Skipped, scan

if TYPE_CHECKING:
    from ..ai.analysis import Analysis

# Below this many files, hashing in-process beats starting a worker pool.
_INLINE_LIMIT = 32
_COMMIT_EVERY = 500
# Windows cannot wait on more worker processes than this; ProcessPoolExecutor refuses to try.
_WINDOWS_MAX_WORKERS = 61

Progress = Callable[[str, int, int], None]  # phase, done, total (0 = unknown)
CheckCancel = Callable[[], None]  # raises ScanCancelled once the scan is cancelled
Record = Callable[[ImageFile, HashResult], None]
HashJob = tuple[ImageFile, bool]  # file, whether it needs a SHA-256


class ScanCancelled(Exception):
    pass


@dataclass(slots=True)
class ScanResult:
    images: list[HashedImage] = field(default_factory=list)
    skipped: Skipped = field(default_factory=list)
    scene_pairs: list[ScenePair] = field(default_factory=list)  # only after an AI pass
    burst_pairs: list[ScenePair] = field(default_factory=list)


def run_scan(
    folders: Iterable[str | Path],
    cache: HashCache | None = None,
    progress: Progress | None = None,
    cancel: Callable[[], bool] | None = None,
    workers: int | None = None,
    analyze: bool = False,
) -> ScanResult:
    """Find and hash all images under `folders`. Raises ScanCancelled if `cancel()` turns true.

    Then finds burst shots (`bursts.burst_pairs`). With `analyze`, also runs the AI
    pass (needs the `ai` extra), downloading the models first if they are missing,
    and finds same-scene pairs.
    """

    def report(phase: str, done: int, total: int) -> None:
        if progress:
            progress(phase, done, total)

    def check_cancel() -> None:
        if cancel and cancel():
            raise ScanCancelled

    result = ScanResult()
    files = _find_files(folders, result.skipped, report, check_cancel)
    result.images, jobs = _split_cached(files, cache)
    recorder = _HashRecorder(result, cache, report, total=len(files))
    try:
        if len(jobs) <= _INLINE_LIMIT:
            _hash_inline(jobs, recorder.record, check_cancel)
        else:
            _hash_in_pool(jobs, recorder.record, check_cancel, workers)
    finally:
        # Keep what was hashed so far, even when cancelled.
        if cache:
            cache.commit()

    def burst_progress(done: int, total: int) -> None:
        check_cancel()
        report("matching bursts", done, total)

    result.burst_pairs = burst_pairs(result.images, progress=burst_progress)
    if analyze:
        _analyze(result, cache, report, check_cancel)
    return result


# --- finding and hashing files ---------------------------------------------


def _find_files(
    folders: Iterable[str | Path], skipped: Skipped, report: Progress, check_cancel: CheckCancel
) -> list[ImageFile]:
    files: list[ImageFile] = []
    for file in scan(folders, skipped):
        check_cancel()
        files.append(file)
        if len(files) % 200 == 0:
            report("scanning", len(files), 0)
    return files


def _split_cached(files: list[ImageFile], cache: HashCache | None) -> tuple[list[HashedImage], list[HashJob]]:
    """Return the images whose hashes are already cached, and the files still to hash."""
    # A content hash can only match between files of the same size.
    size_counts = Counter(file.size for file in files)
    images: list[HashedImage] = []
    jobs: list[HashJob] = []
    for file in files:
        need_sha = size_counts[file.size] > 1
        cached = cache.get(file) if cache else None
        # Entries from before thumbnails were kept are hashed again, once.
        if cached and cached.thumb and (cached.sha256 or not need_sha):
            images.append(cached)
        else:
            jobs.append((file, need_sha))
    return images, jobs


class _HashRecorder:
    """Adds each finished hash to the result and the cache, and reports progress."""

    def __init__(self, result: ScanResult, cache: HashCache | None, report: Progress, total: int) -> None:
        self._result = result
        self._cache = cache
        self._report = report
        self._total = total
        self._done = len(result.images)  # images that came from the cache
        self._report("hashing", self._done, total)

    def record(self, file: ImageFile, hashed: HashResult) -> None:
        _path, sha, phash, width, height, taken_at, thumb, error = hashed
        if error:
            self._result.skipped.append((file.path, error))
        else:
            self._add(HashedImage(file, sha, phash, width, height, taken_at=taken_at, thumb=thumb))
        self._done += 1
        self._report("hashing", self._done, self._total)

    def _add(self, image: HashedImage) -> None:
        self._result.images.append(image)
        if self._cache:
            self._cache.put(image)
            if self._done % _COMMIT_EVERY == 0:
                self._cache.commit()


def _hash_inline(jobs: list[HashJob], record: Record, check_cancel: CheckCancel) -> None:
    for file, need_sha in jobs:
        check_cancel()
        record(file, hash_file(str(file.path), need_sha))


def _hash_in_pool(jobs: list[HashJob], record: Record, check_cancel: CheckCancel, workers: int | None) -> None:
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    if sys.platform == "win32":
        workers = min(workers, _WINDOWS_MAX_WORKERS)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(hash_file, str(file.path), need_sha): file for file, need_sha in jobs}
        try:
            for future in as_completed(futures):
                check_cancel()
                record(futures[future], future.result())
        except BaseException:
            pool.shutdown(wait=True, cancel_futures=True)
            raise


# --- AI pass ---------------------------------------------------------------


def _analyze(result: ScanResult, cache: HashCache | None, report: Progress, check_cancel: CheckCancel) -> None:
    """Add an AI analysis to each image in `result`, then find same-scene pairs."""
    from ..ai import models
    from ..ai.analyzer import analyze_images
    from ..ai.scenes import scene_pairs

    if missing := models.missing():
        models.download(missing, lambda done, total: report("downloading", done, total), lambda: check_cancel() or False)

    found, todo = _split_analysed(result.images, cache, models.MODEL_VERSION)
    total = len(result.images)
    report("analyzing", len(found), total)

    def store(image: HashedImage, analysis: Analysis) -> None:
        if cache:
            cache.put_analysis(image.file, models.MODEL_VERSION, analysis)

    cancelled = False

    def poll() -> bool:
        nonlocal cancelled
        try:
            check_cancel()
        except ScanCancelled:
            cancelled = True
        return cancelled

    try:
        fresh = analyze_images(todo, lambda done, _total: report("analyzing", len(found) + done, total), poll, store)
    finally:
        if cache:
            cache.commit()  # keep finished analyses, even when cancelled
    if cancelled:
        raise ScanCancelled
    found.update(fresh)
    result.images = [replace(image, analysis=found.get(image.file.path)) for image in result.images]
    result.scene_pairs = scene_pairs(result.images)


def _split_analysed(
    images: list[HashedImage], cache: HashCache | None, model_version: str
) -> tuple[dict[Path, Analysis], list[HashedImage]]:
    """Return the analyses already cached, by path, and the images still to analyse."""
    found: dict[Path, Analysis] = {}
    todo: list[HashedImage] = []
    for image in images:
        cached = cache.get_analysis(image.file, model_version) if cache else None
        if cached:
            found[image.file.path] = cached
        else:
            todo.append(image)
    return found, todo
