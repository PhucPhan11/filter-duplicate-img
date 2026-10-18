"""Group hashed images into sets of exact and near duplicates."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path
from typing import Literal

from .hashing import HashedImage
from .keeper import rank, suggested_removals

DEFAULT_THRESHOLD = 6
MAX_THRESHOLD = 16
DEFAULT_SCENE_SIMILARITY = 0.92

# (path, path, cosine similarity), as made by ai.scenes.scene_pairs
ScenePair = tuple[Path, Path, float]


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


class UnionFind:
    def __init__(self, size: int) -> None:
        self._parent = list(range(size))

    def find(self, item: int) -> int:
        parent = self._parent
        while parent[item] != item:
            parent[item] = parent[parent[item]]
            item = parent[item]
        return item

    def union(self, a: int, b: int) -> None:
        root_a, root_b = self.find(a), self.find(b)
        if root_a != root_b:
            self._parent[root_b] = root_a


class BKTree:
    """Metric tree over integers under Hamming distance."""

    def __init__(self) -> None:
        self._root: tuple[int, dict] | None = None

    def add(self, value: int) -> None:
        if self._root is None:
            self._root = (value, {})
            return
        node = self._root
        while True:
            distance = hamming(value, node[0])
            if distance == 0:
                return
            child = node[1].get(distance)
            if child is None:
                node[1][distance] = (value, {})
                return
            node = child

    def query(self, value: int, radius: int) -> list[int]:
        """Return every stored value within `radius` of `value`."""
        if self._root is None:
            return []
        found = []
        stack = [self._root]
        while stack:
            node_value, children = stack.pop()
            distance = hamming(value, node_value)
            if distance <= radius:
                found.append(node_value)
            for edge, child in children.items():
                if distance - radius <= edge <= distance + radius:
                    stack.append(child)
        return found


@dataclass(frozen=True, slots=True)
class DuplicateGroup:
    images: tuple[HashedImage, ...]  # best keeper first
    kind: Literal["exact", "similar", "scene"]  # scene: linked by the AI, not by hashes alone
    max_distance: int
    suggested: frozenset[Path] = field(default=frozenset(), compare=False)  # default removal marks

    @property
    def keeper(self) -> HashedImage:
        return self.images[0]

    @property
    def reclaimable(self) -> int:
        """Bytes freed by removing the files suggested for removal."""
        return sum(image.file.size for image in self.images if image.file.path in self.suggested)


def _max_distance(images: Sequence[HashedImage]) -> int:
    hashes = list({image.phash for image in images})
    if len(hashes) > 200:  # avoid a quadratic blow-up on huge groups
        return max(hamming(hashes[0], other) for other in hashes)
    return max((hamming(a, b) for a, b in combinations(hashes, 2)), default=0)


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

    # Remember the hash-only grouping, to tell which groups the AI links created.
    hash_group = [links.find(index) for index in range(len(images))]
    index_of = {image.file.path: index for index, image in enumerate(images)}
    for path_a, path_b, similarity in scene_pairs:
        a, b = index_of.get(path_a), index_of.get(path_b)
        if similarity >= scene_similarity and a is not None and b is not None:
            links.union(a, b)

    members: dict[int, list[int]] = {}
    for index in range(len(images)):
        members.setdefault(links.find(index), []).append(index)

    groups = []
    for indexes in members.values():
        if len(indexes) < 2:
            continue
        group = [images[index] for index in indexes]
        digests = {image.sha256 for image in group}
        if len({hash_group[index] for index in indexes}) > 1:
            kind = "scene"
        elif len(digests) == 1 and None not in digests:
            kind = "exact"
        else:
            kind = "similar"
        ranked = tuple(rank(group))
        suggested = suggested_removals(ranked, same_scene=kind == "scene")
        groups.append(DuplicateGroup(ranked, kind, _max_distance(group), suggested))
    groups.sort(key=lambda group: (-group.reclaimable, str(group.keeper.file.path)))
    return groups
