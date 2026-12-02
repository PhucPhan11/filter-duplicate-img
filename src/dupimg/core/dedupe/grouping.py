"""Group hashed images into sets of exact and near duplicates."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Literal

from ..ai.analysis import BLUR_CANDIDATE, blur_ratios
from ..imaging.hashing import HashedImage
from .bursts import SPAN_LIMIT
from .keeper import rank, suggested_removals
from .structures import BKTree, UnionFind, hamming

DEFAULT_THRESHOLD = 6
MAX_THRESHOLD = 16
DEFAULT_SCENE_SIMILARITY = 0.92

# (path, path, similarity), as made by ai.scenes.scene_pairs and bursts.burst_pairs
ScenePair = tuple[Path, Path, float]
# burst: needed a burst link (bursts.burst_pairs); scene: needed an AI link;
# blurry: not duplicates, but photos in no group that are much softer than those taken around them
GroupKind = Literal["exact", "similar", "burst", "scene", "blurry"]


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    images: tuple[HashedImage, ...]  # best keeper first
    kind: GroupKind
    max_distance: int
    suggested: frozenset[Path] = field(default=frozenset(), compare=False)  # default removal marks
    ratios: tuple[float, ...] = field(default=(), compare=False)  # blurry only: sharpness against nearby photos

    @property
    def keeper(self) -> HashedImage:
        return self.images[0]

    @property
    def reclaimable(self) -> int:
        """Bytes freed by removing the files suggested for removal."""
        return sum(image.file.size for image in self.images if image.file.path in self.suggested)


def build_groups(
    images: Sequence[HashedImage],
    threshold: int = DEFAULT_THRESHOLD,
    scene_pairs: Iterable[ScenePair] = (),
    scene_similarity: float = DEFAULT_SCENE_SIMILARITY,
    burst_pairs: Iterable[ScenePair] = (),
) -> list[DuplicateGroup]:
    """Group images whose bytes match or whose pHashes are within `threshold` bits.

    Pairs from `burst_pairs` are linked too (kind "burst"), then pairs from
    `scene_pairs` at or above `scene_similarity` (kind "scene"). These soft links
    are made strongest first and never stretch a group over more than SPAN_LIMIT
    seconds, so a long event does not chain into one group; hash matches have no
    time limit. Matches are transitive, so a group can chain A~B~C even when A
    and C are further apart than the threshold. Largest reclaimable space comes first.
    """
    links = _SpanLinks(images)
    _link_by_hash(links, images, threshold)
    # Remember the grouping before each kind of soft link, to tell which kind a group needed.
    hash_group = links.snapshot()
    _link_soft(links, images, burst_pairs, min_score=-1.0)
    burst_group = links.snapshot()
    _link_soft(links, images, scene_pairs, scene_similarity)

    members: dict[int, list[int]] = {}
    for index in range(len(images)):
        members.setdefault(links.find(index), []).append(index)

    groups = []
    for indexes in members.values():
        if len(indexes) > 1:
            if len({burst_group[index] for index in indexes}) > 1:
                needed: GroupKind | None = "scene"
            elif len({hash_group[index] for index in indexes}) > 1:
                needed = "burst"
            else:
                needed = None
            groups.append(_make_group([images[index] for index in indexes], needed))
    groups.sort(key=lambda group: (-group.reclaimable, str(group.keeper.file.path)))
    return groups


class _SpanLinks(UnionFind):
    """Union-find that also knows the earliest and latest capture time in each set."""

    def __init__(self, images: Sequence[HashedImage]) -> None:
        super().__init__(len(images))
        self._span = {index: (image.time, image.time) for index, image in enumerate(images)}

    def union(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            merged = self._merged(root_a, root_b)
            super().union(a, b)
            self._span[self.find(a)] = merged

    def union_within(self, a: int, b: int, limit: float) -> None:
        """Join the sets of `a` and `b` unless the result would span more than `limit` seconds."""
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            start, end = self._merged(root_a, root_b)
            if end - start <= limit:
                self.union(a, b)

    def snapshot(self) -> list[int]:
        return [self.find(index) for index in range(len(self._span))]

    def _merged(self, root_a: int, root_b: int) -> tuple[float, float]:
        (start_a, end_a), (start_b, end_b) = self._span[root_a], self._span[root_b]
        return min(start_a, start_b), max(end_a, end_b)


def _link_by_hash(links: UnionFind, images: Sequence[HashedImage], threshold: int) -> None:
    """Link images with the same bytes, or with pHashes within `threshold` bits."""
    by_sha: dict[str, int] = {}
    by_phash: dict[int, int] = {}
    for index, image in enumerate(images):
        if image.sha256:
            links.union(by_sha.setdefault(image.sha256, index), index)
        links.union(by_phash.setdefault(image.phash, index), index)

    if threshold > 0:
        tree = BKTree()
        for value, index in by_phash.items():
            for neighbour in tree.query(value, threshold):
                links.union(by_phash[neighbour], index)
            tree.add(value)


def _link_soft(links: _SpanLinks, images: Sequence[HashedImage], pairs: Iterable[ScenePair], min_score: float) -> None:
    """Link the pairs scoring at least `min_score`, strongest first, ignoring files not in `images`."""
    index_of = {image.file.path: index for index, image in enumerate(images)}
    for path_a, path_b, _score in sorted((pair for pair in pairs if pair[2] >= min_score), key=lambda pair: -pair[2]):
        a, b = index_of.get(path_a), index_of.get(path_b)
        if a is not None and b is not None:
            links.union_within(a, b, SPAN_LIMIT)


def _make_group(images: Sequence[HashedImage], needed: GroupKind | None) -> DuplicateGroup:
    kind = needed or _kind(images)
    ranked = tuple(rank(images))
    suggested = suggested_removals(ranked, same_scene=kind in ("burst", "scene"))
    return DuplicateGroup(ranked, kind, _max_distance(images), suggested)


def _kind(images: Sequence[HashedImage]) -> GroupKind:
    digests = {image.sha256 for image in images}
    return "exact" if len(digests) == 1 and None not in digests else "similar"


def _max_distance(images: Sequence[HashedImage]) -> int:
    hashes = list({image.phash for image in images})
    if len(hashes) > 200:  # avoid a quadratic blow-up on huge groups
        return max(hamming(hashes[0], other) for other in hashes)
    return max((hamming(a, b) for a, b in combinations(hashes, 2)), default=0)


def blurry_group(images: Sequence[HashedImage], groups: Iterable[DuplicateGroup], limit: float = BLUR_CANDIDATE) -> DuplicateGroup | None:
    """The analysed photos in none of `groups` that are much softer than photos taken around them, softest first.

    Nothing is suggested for removal: sharpness alone cannot tell a ruined photo from
    a dark or soft one that is still worth keeping, so the user decides.
    """
    analysed = [image for image in images if image.analysis is not None]
    grouped = {image.file.path for group in groups for image in group.images}
    found = sorted(
        (
            (ratio, str(image.file.path), image)
            for image, ratio in zip(analysed, blur_ratios([image.analysis for image in analysed]))
            if ratio < limit and image.file.path not in grouped
        ),
        key=lambda item: item[:2],
    )
    if not found:
        return None
    return DuplicateGroup(tuple(image for *_, image in found), "blurry", 0, ratios=tuple(ratio for ratio, *_ in found))
