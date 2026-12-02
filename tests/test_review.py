from pathlib import Path

import pytest

from dupimg.core.ai.analysis import Analysis
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.pipeline import ScanResult
from dupimg.core.dedupe.review import ReviewSession
from dupimg.core.imaging.scanner import ImageFile

A, B, C, D = (Path(name) for name in ("a.jpg", "b.jpg", "c.jpg", "d.jpg"))


def fake(path: Path, size: int, phash: int, analysis: Analysis | None = None) -> HashedImage:
    return HashedImage(ImageFile(path, size, 0), None, phash, 100, 100, analysis)


def analysed(path: Path, size: int, phash: int, aesthetic: float) -> HashedImage:
    return fake(path, size, phash, Analysis(b"", 100.0, 0.0, 0.0, aesthetic, 0, 0.0, 0.0))


def regroup(session: ReviewSession, threshold: int = 2, use_ai: bool = False) -> None:
    session.regroup(threshold, use_ai, scene_similarity=0.9)


@pytest.fixture
def session() -> ReviewSession:
    """Two pairs, A+B and C+D, that join into one group at threshold 8. A is the best file, then B, C, D."""
    session = ReviewSession()
    session.load(ScanResult([fake(A, 40, 0), fake(B, 30, 0b1), fake(C, 20, 0xFF), fake(D, 10, 0x1FF)]))
    regroup(session)
    return session


def group_of(session: ReviewSession, path: Path):
    return next(group for group in session.groups if path in {image.file.path for image in group.images})


def test_everything_but_the_keeper_is_marked_by_default(session):
    assert len(session.groups) == 2
    assert session.marked == {B, D}
    assert session.removal_size == 40


def test_choices_survive_a_threshold_change(session):
    assert session.set_removed(group_of(session, B), B, False)
    regroup(session, threshold=8)
    assert len(session.groups) == 1
    assert session.marked == {C, D}
    regroup(session)
    assert session.marked == {D}


def test_the_last_kept_file_cannot_be_marked(session):
    assert not session.set_removed(group_of(session, A), A, True)
    assert session.marked == {B, D}
    regroup(session)  # the refused choice was not remembered either
    assert session.marked == {B, D}


def test_regrouping_never_marks_a_whole_group(session):
    # Swap the kept file in the first pair. Joined with C+D, nothing would be left to keep.
    pair = group_of(session, A)
    assert session.set_removed(pair, B, False)
    assert session.set_removed(pair, A, True)
    session.forget([B])
    regroup(session, threshold=8)
    assert len(session.groups) == 1
    assert session.marked == {C, D}  # A is the best file left, so it is kept after all


def test_keep_all_unmarks_one_group_and_is_remembered(session):
    session.keep_all(group_of(session, A))
    assert session.marked == {D}
    regroup(session)
    assert session.marked == {D}


def test_forgotten_files_leave_the_groups_and_lose_their_choices(session):
    images = list(session.images)
    session.keep_all(group_of(session, A))
    session.forget([B])
    regroup(session)
    assert len(session.groups) == 1 and session.marked == {D}

    session.images = images  # if B comes back, its old choice must not
    regroup(session)
    assert session.marked == {B, D}


def test_a_new_scan_clears_earlier_choices(session):
    session.keep_all(group_of(session, A))
    session.load(ScanResult(list(session.images)))
    regroup(session)
    assert session.marked == {B, D}


def test_without_ai_analyses_and_scene_pairs_are_ignored():
    # B looks better to the AI, but A is the larger file. Only the scene pair links C.
    images = [analysed(A, 40, 0, 1.0), analysed(B, 30, 0b11111, 9.0), analysed(C, 20, 0xFFFF_FFFF, 5.0)]
    session = ReviewSession()
    session.load(ScanResult(images, scene_pairs=[(B, C, 0.95)]))

    regroup(session, threshold=5, use_ai=True)
    assert [group.kind for group in session.groups] == ["scene"]
    assert len(session.groups[0].images) == 3 and session.groups[0].keeper.file.path == B

    regroup(session, threshold=5, use_ai=False)
    assert [group.kind for group in session.groups] == ["similar"]
    assert [image.file.path for image in session.groups[0].images] == [A, B]
    assert all(image.analysis is None for image in session.groups[0].images)
    assert all(image.analysis for image in session.images)  # kept for when AI is turned back on


def test_kept_is_every_image_not_marked_including_ungrouped_ones(session):
    lone = Path("lone.jpg")
    session.load(ScanResult([*session.images, fake(lone, 5, 0xFFFF_FFFF_0000)]))
    regroup(session)
    assert {image.file.path for image in session.kept()} == {A, C, lone}
    session.keep_all(group_of(session, A))
    assert {image.file.path for image in session.kept()} == {A, B, C, lone}
