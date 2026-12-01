"""Remove duplicates. The only removal path is the Recycle Bin."""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass, field
from pathlib import Path

from send2trash import send2trash

from .grouping import DuplicateGroup
from .scanner import ImageFile


@dataclass(slots=True)
class TrashResult:
    trashed: list[Path] = field(default_factory=list)
    failed: list[tuple[Path, str]] = field(default_factory=list)


def _problem(file: ImageFile) -> str | None:
    """Why `file` is no longer the file that was scanned, or None if it is unchanged."""
    try:
        stat = file.path.stat()
    except OSError:
        return "file no longer exists"
    if stat.st_size != file.size or stat.st_mtime_ns != file.mtime_ns:
        return "file changed since the scan"
    return None


def remove_from_groups(groups: Iterable[DuplicateGroup], remove: Collection[Path]) -> TrashResult:
    """Send the files in `remove` to the Recycle Bin, group by group.

    A group is left untouched unless at least one of its other files is unchanged
    since the scan (a replaced file may no longer be a copy), and a file is left
    alone if it changed since it was scanned.
    """
    result = TrashResult()
    for group in groups:
        targets = [image for image in group.images if image.file.path in remove]
        if not targets:
            continue
        kept = [image for image in group.images if image.file.path not in remove]
        if all(_problem(image.file) for image in kept):
            reason = "no file kept in its group is unchanged since the scan"
            result.failed.extend((image.file.path, reason) for image in targets)
            continue
        for image in targets:
            path = image.file.path
            if problem := _problem(image.file):
                result.failed.append((path, problem))
                continue
            try:
                send2trash(str(path))
            except Exception as exc:  # send2trash raises platform-specific errors
                result.failed.append((path, str(exc) or type(exc).__name__))
            else:
                result.trashed.append(path)
    return result
