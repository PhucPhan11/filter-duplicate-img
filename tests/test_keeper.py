"""Which file is kept and which are suggested for removal. Needs no AI packages."""

from pathlib import Path

import pytest

from dupimg.core.ai.analysis import REJECT_GAP, Analysis, assess
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.keeper import rank, shots, suggested_removals
from dupimg.core.imaging.scanner import ImageFile

# pHashes far enough apart to be different shots.
SHOT_A, SHOT_B = 0, 0xFFFF


def analysis(sharpness=100.0, highlights=0.0, shadows=0.0, aesthetic=6.0, faces=0, eyes_closed=0.0) -> Analysis:
    return Analysis(b"", sharpness, highlights, shadows, aesthetic, faces, eyes_closed, taken_at=0.0)


def photo(name: str, phash=SHOT_A, width=100, mtime=0, analysed=True, **fields) -> HashedImage:
    found = analysis(**fields) if analysed else None
    return HashedImage(ImageFile(Path(name), 1000, mtime), None, phash, width, 100, found)


def names(images) -> list[str]:
    return [image.file.path.name for image in images]


def removals(images, same_scene=True) -> set[str]:
    return {path.name for path in suggested_removals(rank(images), same_scene)}


# --- file order ------------------------------------------------------------


@pytest.mark.parametrize(
    ("better", "worse"),
    [
        (photo("long-name.jpg", mtime=1, analysed=False), photo("a.jpg", mtime=2, analysed=False)),
        (photo("b.jpg", analysed=False), photo("a-copy.jpg", analysed=False)),
        (photo("a.jpg", analysed=False), photo("b.jpg", analysed=False)),
    ],
    ids=["older beats shorter path", "shorter path beats alphabetical", "alphabetical last"],
)
def test_ties_are_broken_the_same_way_whatever_the_input_order(better, worse):
    assert rank([better, worse]) == rank([worse, better]) == [better, worse]


# --- files of one shot -----------------------------------------------------


def test_sharp_file_of_another_shot_is_kept_over_its_larger_blurry_copy():
    keeper = photo("keeper.jpg", SHOT_A, aesthetic=6.5)
    sharp = photo("sharp.jpg", SHOT_B)
    upscaled = photo("upscaled.jpg", SHOT_B, width=200, sharpness=10)
    assert removals([keeper, sharp, upscaled]) == {"upscaled.jpg"}


def test_keeper_is_the_sharp_file_when_its_larger_copy_is_blurry():
    sharp = photo("sharp.jpg")
    upscaled = photo("upscaled.jpg", width=200, sharpness=10)
    assert names(rank([upscaled, sharp])) == ["sharp.jpg", "upscaled.jpg"]
    assert removals([upscaled, sharp], same_scene=False) == {"upscaled.jpg"}


def test_raw_of_another_shot_is_kept_over_its_slightly_sharper_jpeg():
    keeper = photo("keeper.jpg", SHOT_A, aesthetic=7.0)
    raw = photo("other.arw", SHOT_B, sharpness=80)
    jpeg = photo("other.jpg", SHOT_B, sharpness=100)
    assert removals([keeper, jpeg, raw]) == {"other.jpg"}


def test_near_identical_photos_are_one_shot_except_in_very_large_groups():
    close = [photo(f"{phash}.jpg", phash, analysed=False) for phash in range(16)]
    assert len(shots(close)) == 1

    many = [photo(f"{phash}.jpg", phash, analysed=False) for phash in range(301)]
    copy = photo("copy.jpg", phash=7, analysed=False)
    found = shots([*many, copy])
    assert len(found) == 301  # only the identical pHash is joined
    assert [set(names(shot)) for shot in found if len(shot) > 1] == [{"7.jpg", "copy.jpg"}]


# --- different shots of one scene ------------------------------------------


@pytest.mark.parametrize(("behind", "removed"), [(REJECT_GAP, {"other.jpg"}), (REJECT_GAP - 0.125, set())])
def test_another_shot_is_suggested_only_from_the_reject_gap(behind, removed):
    keeper = photo("keeper.jpg", SHOT_A, aesthetic=6.0)
    other = photo("other.jpg", SHOT_B, aesthetic=6.0 - behind)
    assert removals([keeper, other]) == removed


def test_a_flaw_counts_against_a_shot_only_when_the_keeper_does_not_share_it():
    # The scores are within the gap, so only the overexposure can decide.
    bright = photo("bright.jpg", SHOT_B, aesthetic=7.0, highlights=0.2)
    assert removals([photo("clean.jpg", SHOT_A, aesthetic=6.0), bright]) == {"bright.jpg"}

    also_bright = photo("also-bright.jpg", SHOT_A, aesthetic=7.5, highlights=0.2)
    assert removals([also_bright, bright]) == set()


def test_scene_with_a_photo_that_was_not_analysed_keeps_the_best_file_of_every_shot():
    # Without every score, shots cannot be compared, so only true copies may be suggested.
    first = photo("first.jpg", SHOT_A, width=200)
    copy = photo("copy.jpg", SHOT_A, analysed=False)
    other = photo("other.jpg", SHOT_B, aesthetic=1.0, sharpness=1.0)
    assert names(rank([other, copy, first]))[0] == "first.jpg"  # file order, not scores
    assert removals([other, copy, first]) == {"copy.jpg"}


# --- scores and flaws ------------------------------------------------------


def test_assess_judges_each_photo_against_the_sharpest_one():
    sharp, soft = analysis(sharpness=100), analysis(sharpness=49)
    assert [flaws for _score, flaws in assess([sharp, soft])] == [[], ["blurry"]]
    assert assess([soft])[0][1] == []  # nothing sharper to compare it with
    assert assess([analysis(sharpness=0), analysis(sharpness=0)])[0][1] == []
    assert assess([]) == []


def test_assess_lists_every_flaw_and_ignores_eyes_without_a_face():
    flawed = analysis(faces=1, eyes_closed=0.9, highlights=0.3, shadows=0.3)
    (score, flaws), (clean_score, clean_flaws) = assess([flawed, analysis(faces=0, eyes_closed=0.9)])
    assert flaws == ["eyes closed", "overexposed", "too dark"] and clean_flaws == []
    assert score < clean_score


def test_dark_photo_scores_lower_but_a_little_shadow_is_free():
    normal, slightly_dark, dark = (score for score, _ in assess([analysis(), analysis(shadows=0.05), analysis(shadows=0.4)]))
    assert dark < slightly_dark == normal
