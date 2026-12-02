"""Decide which file in a duplicate group is the best one to keep."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from itertools import combinations

from ..ai import analysis as ai
from ..imaging.hashing import HashedImage
from ..imaging.scanner import RAW_EXTENSIONS
from .structures import UnionFind, hamming

LOSSLESS_EXTENSIONS = RAW_EXTENSIONS | {".png", ".bmp", ".tif", ".tiff"}
# Files whose pHashes are this close are copies of one shot, not separate shots.
SHOT_DISTANCE = 4
# Past this many images, only identical pHashes count as one shot (pairwise checks get slow).
_PAIRWISE_LIMIT = 300


def _rank_key(image: HashedImage) -> tuple:
    path = image.file.path
    return (
        -image.pixels,
        path.suffix.lower() not in LOSSLESS_EXTENSIONS,
        -image.file.size,
        image.file.mtime_ns,
        len(str(path)),
        str(path),
    )


def shots(images: Sequence[HashedImage]) -> list[list[HashedImage]]:
    """Split images into shots: copies of one photo (same bytes or near-identical pHash).

    Each shot is ordered best file first; shots come in input order of their first member.
    When every image was analysed, a copy much softer than the rest of its shot (an
    edited or resampled version) goes last.
    """
    links = UnionFind(len(images))
    first_with: dict[object, int] = {}
    for index, image in enumerate(images):
        for key in (image.sha256, image.phash):
            if key is not None:
                links.union(first_with.setdefault(key, index), index)
    if len(images) <= _PAIRWISE_LIMIT:
        for a, b in combinations(range(len(images)), 2):
            if hamming(images[a].phash, images[b].phash) <= SHOT_DISTANCE:
                links.union(a, b)

    members: dict[int, list[HashedImage]] = {}
    for index, image in enumerate(images):
        members.setdefault(links.find(index), []).append(image)
    if not _analysed(images):
        return [sorted(shot, key=_rank_key) for shot in members.values()]
    return [_sharp_files_first(shot) for shot in members.values()]


def _sharp_files_first(shot: Sequence[HashedImage]) -> list[HashedImage]:
    sharpest = max(image.analysis.sharpness for image in shot)
    return sorted(shot, key=lambda image: (ai.blurry(image.analysis, sharpest), _rank_key(image)))


def _analysed(images: Sequence[HashedImage]) -> bool:
    return bool(images) and all(image.analysis is not None for image in images)


def rank(images: Iterable[HashedImage]) -> list[HashedImage]:
    """Best keeper first.

    Without an AI analysis: most pixels, lossless, largest file, oldest, shortest path.
    With one for every image: the best-scoring shot comes first. Within a shot,
    `shots` puts much softer copies last and otherwise uses the order above, so a
    RAW stays ahead of its own JPEG.
    """
    images = list(images)
    if not _analysed(images):
        return sorted(images, key=_rank_key)
    groups = shots(images)
    quality = dict(zip(map(id, images), ai.scores([image.analysis for image in images])))
    groups.sort(key=lambda shot: (-max(quality[id(image)] for image in shot), _rank_key(shot[0])))
    return [image for shot in groups for image in shot]


def suggested_removals(images: Sequence[HashedImage], same_scene: bool) -> frozenset:
    """Paths to mark for removal by default; `images` must already be ranked.

    Copies of one photo keep only the best file. Photos of the same scene are
    different shots, so one is only suggested when it scores clearly worse than
    the keeper or has an obvious flaw; the best file of every other shot is kept.
    If any photo was not analysed, the shots cannot be compared and none is dropped.
    """
    if not same_scene:
        return frozenset(image.file.path for image in images[1:])
    if not _analysed(images):
        return frozenset(image.file.path for shot in shots(images) for image in shot[1:])
    keeper = images[0]
    quality = dict(zip(map(id, images), ai.scores([image.analysis for image in images])))
    sharpest = max(image.analysis.sharpness for image in images)
    # A flaw the keeper shares (a snow scene is bright everywhere) does not count against a shot.
    keeper_flaws = set(ai.reasons(keeper.analysis, sharpest))
    remove = set()
    for shot in shots(images):
        best = shot[0]
        remove.update(image.file.path for image in shot[1:])
        if best is keeper:
            continue
        worse = quality[id(keeper)] - quality[id(best)] >= ai.REJECT_GAP
        if worse or set(ai.reasons(best.analysis, sharpest)) - keeper_flaws:
            remove.add(best.file.path)
    remove.discard(keeper.file.path)
    return frozenset(remove)
