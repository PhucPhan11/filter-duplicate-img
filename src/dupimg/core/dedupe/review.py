"""State of one review: the groups found, and which files are marked for removal."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

from .grouping import DuplicateGroup, ScenePair, blurry_group, build_groups
from ..imaging.hashing import HashedImage
from .pipeline import ScanResult


class ReviewSession:
    """Holds the last scan and the user's choices.

    No duplicate group is ever fully marked for removal. The blurry list is the
    exception: its photos have no copies, nothing in it is marked unless the user
    marks it, and then any of them may go.
    """

    def __init__(self) -> None:
        self.images: list[HashedImage] = []
        self.groups: list[DuplicateGroup] = []
        self.blurry: DuplicateGroup | None = None  # only with AI analysis
        self.marked: set[Path] = set()  # files marked for removal
        self._scene_pairs: list[ScenePair] = []
        self._burst_pairs: list[ScenePair] = []
        self._overrides: dict[Path, bool] = {}  # explicit choices (True = remove), kept when regrouping

    @property
    def listed(self) -> list[DuplicateGroup]:
        """What the review shows: the duplicate groups, then the blurry list if there is one."""
        return [*self.groups, self.blurry] if self.blurry else list(self.groups)

    @property
    def removal_size(self) -> int:
        """Total bytes of the files marked for removal."""
        return sum(image.file.size for group in self.listed for image in group.images if image.file.path in self.marked)

    def kept(self) -> list[HashedImage]:
        """Every scanned image not marked for removal, including those in no group."""
        return [image for image in self.images if image.file.path not in self.marked]

    def load(self, result: ScanResult) -> None:
        """Start reviewing a new scan. Call `regroup` afterwards to build its groups."""
        self.images = result.images
        self._scene_pairs = result.scene_pairs
        self._burst_pairs = result.burst_pairs
        self._overrides.clear()

    def regroup(self, threshold: int, use_ai: bool, scene_similarity: float, use_bursts: bool = True) -> None:
        """Rebuild groups from the hashes in memory and re-apply the user's choices."""
        if use_ai:
            images, pairs = self.images, self._scene_pairs
        else:  # without AI, rank and group exactly as before the analysis
            images = [replace(image, analysis=None) if image.analysis else image for image in self.images]
            pairs = []
        bursts = self._burst_pairs if use_bursts else []
        self.groups = build_groups(images, threshold, pairs, scene_similarity, bursts)
        self.marked = set()
        for group in self.groups:
            self.marked |= self._marks_for(group)
        self.blurry = blurry_group(images, self.groups) if use_ai else None
        if self.blurry:
            self.marked |= {image.file.path for image in self.blurry.images if self._overrides.get(image.file.path, False)}

    def set_removed(self, group: DuplicateGroup, path: Path, removed: bool) -> bool:
        """Mark or unmark one file. Returns False, changing nothing, if no file in a duplicate group would be kept."""
        if removed and group.kind != "blurry" and all(image.file.path in self.marked or image.file.path == path for image in group.images):
            return False
        self._overrides[path] = removed
        if removed:
            self.marked.add(path)
        else:
            self.marked.discard(path)
        return True

    def keep_all(self, group: DuplicateGroup) -> None:
        for image in group.images:
            self._overrides[image.file.path] = False
            self.marked.discard(image.file.path)

    def forget(self, paths: Iterable[Path]) -> None:
        """Drop files from the scan. Call `regroup` afterwards to update the groups."""
        gone = set(paths)
        self.images = [image for image in self.images if image.file.path not in gone]
        for path in gone:
            self._overrides.pop(path, None)

    def _marks_for(self, group: DuplicateGroup) -> set[Path]:
        paths = [image.file.path for image in group.images]
        marked = {path for path in paths if self._overrides.get(path, path in group.suggested)}
        if len(marked) == len(paths):  # earlier choices must never empty a regrouped set
            marked.discard(paths[0])
        return marked
