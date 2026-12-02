"""Remove duplicates. The only removal path is the Recycle Bin."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from send2trash import send2trash

from ..imaging.hashing import HashedImage
from ..imaging.scanner import file_problem
from .grouping import DuplicateGroup


@dataclass(slots=True)
class TrashResult:
    trashed: list[Path] = field(default_factory=list)
    failed: list[tuple[Path, str]] = field(default_factory=list)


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
        if all(file_problem(image.file) for image in kept):
            reason = "no file kept in its group is unchanged since the scan"
            result.failed.extend((image.file.path, reason) for image in targets)
            continue
        _trash(targets, result)
    return result


def remove_files(images: Sequence[HashedImage], remove: Collection[Path]) -> TrashResult:
    """Send the images in `remove` to the Recycle Bin one by one, with no copy kept.

    Only for photos the user marked themselves, such as the blurry list. A file is
    left alone if it changed since it was scanned.
    """
    result = TrashResult()
    _trash([image for image in images if image.file.path in remove], result)
    return result


def _trash(targets: Iterable[HashedImage], result: TrashResult) -> None:
    for image in targets:
        path = image.file.path
        if problem := file_problem(image.file):
            result.failed.append((path, problem))
            continue
        try:
            send2trash(str(path))
        except Exception as exc:  # send2trash raises platform-specific errors
            result.failed.append((path, str(exc) or type(exc).__name__))
        else:
            result.trashed.append(path)
