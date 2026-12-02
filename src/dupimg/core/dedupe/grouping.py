"""Group hashed images into sets of exact and near duplicates."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Literal

from ..imaging.hashing import HashedImage
from .keeper import rank, suggested_removals
from .structures import BKTree, UnionFind, hamming

DEFAULT_THRESHOLD = 6
MAX_THRESHOLD = 16
DEFAULT_SCENE_SIMILARITY = 0.92

# (path, path, cosine similarity), as made by ai.scenes.scene_pairs
ScenePair = tuple[Path, Path, float]
GroupKind = Literal["exact", "similar", "scene"]  # scene: linked by the AI, not by hashes alone


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    images: tuple[HashedImage, ...]  # best keeper first
    kind: GroupKind
    max_distance: int
    suggested: frozenset[Path] = field(default=frozenset(), compare=False)  # default removal marks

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
) -> list[DuplicateGroup]:
    """Group images whose bytes match or whose pHashes are within `threshold` bits.

    Pairs from `scene_pairs` at or above `scene_similarity` are linked too; a group
    that needed such a link has kind "scene". Matches are transitive, so a group can
    chain A~B~C even when A and C are further apart than the threshold. Largest
    reclaimable space comes first.
    """
    links = UnionFind(len(images))
    _link_by_hash(links, images, threshold)
    # Remember the hash-only grouping, to tell which groups the AI links created.
    hash_group = [links.find(index) for index in range(len(images))]
    _link_scenes(links, images, scene_pairs, scene_similarity)

    members: dict[int, list[int]] = {}
    for index in range(len(images)):
        members.setdefault(links.find(index), []).append(index)

    groups = []
    for indexes in members.values():
        if len(indexes) > 1:
            needed_scene_link = len({hash_group[index] for index in indexes}) > 1
            groups.append(_make_group([images[index] for index in indexes], needed_scene_link))
    groups.sort(key=lambda group: (-group.reclaimable, str(group.keeper.file.path)))
    return groups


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


def _link_scenes(
    links: UnionFind, images: Sequence[HashedImage], scene_pairs: Iterable[ScenePair], scene_similarity: float
) -> None:
    """Link the pairs that look alike enough, ignoring files that are not in `images`."""
    index_of = {image.file.path: index for index, image in enumerate(images)}
    for path_a, path_b, similarity in scene_pairs:
        a, b = index_of.get(path_a), index_of.get(path_b)
        if similarity >= scene_similarity and a is not None and b is not None:
            links.union(a, b)


def _make_group(images: Sequence[HashedImage], needed_scene_link: bool) -> DuplicateGroup:
    kind = _kind(images, needed_scene_link)
    ranked = tuple(rank(images))
    suggested = suggested_removals(ranked, same_scene=kind == "scene")
    return DuplicateGroup(ranked, kind, _max_distance(images), suggested)


def _kind(images: Sequence[HashedImage], needed_scene_link: bool) -> GroupKind:
    if needed_scene_link:
        return "scene"
    digests = {image.sha256 for image in images}
    return "exact" if len(digests) == 1 and None not in digests else "similar"


def _max_distance(images: Sequence[HashedImage]) -> int:
    hashes = list({image.phash for image in images})
    if len(hashes) > 200:  # avoid a quadratic blow-up on huge groups
        return max(hamming(hashes[0], other) for other in hashes)
    return max((hamming(a, b) for a, b in combinations(hashes, 2)), default=0)
