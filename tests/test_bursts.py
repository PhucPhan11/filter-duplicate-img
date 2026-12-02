from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from conftest import make_picture
from dupimg.core.dedupe import bursts, cli
from dupimg.core.dedupe.grouping import build_groups
from dupimg.core.dedupe.pipeline import ScanCancelled, ScanResult, run_scan
from dupimg.core.dedupe.review import ReviewSession
from dupimg.core.imaging.hashing import HashedImage, grey_thumbnail
from dupimg.core.imaging.scanner import ImageFile

SCENE = make_picture(1, (900, 600))


def reframed(dx=0, dy=0, zoom=1.0) -> Image.Image:
    """The same scene shot again, a little to the side or zoomed in."""
    width, height = 720 / zoom, 480 / zoom
    left, top = 90 + dx - (width - 720) / 2, 60 + dy - (height - 480) / 2
    return SCENE.crop((round(left), round(top), round(left + width), round(top + height))).resize((720, 480))


def shot(name: str, picture: Image.Image, at: float, phash: int = 0) -> HashedImage:
    return HashedImage(ImageFile(Path(name), 1000, 0), None, phash, 720, 480, taken_at=at, thumb=grey_thumbnail(picture))


def pair_names(pairs) -> set[tuple[str, str]]:
    return {(a.name, b.name) for a, b, _score in pairs}


@pytest.mark.parametrize("variant", [reframed(), reframed(dx=40), reframed(dy=-25), reframed(zoom=1.1), reframed(dx=25, zoom=0.92)])
def test_reframed_or_zoomed_shots_of_one_scene_match(variant):
    assert bursts.shift_similarity(grey_thumbnail(reframed()), grey_thumbnail(variant)) >= bursts.MIN_SIMILARITY


@pytest.mark.parametrize("seed", [2, 3, 4])
def test_different_scenes_do_not_match(seed):
    assert bursts.shift_similarity(grey_thumbnail(reframed()), grey_thumbnail(make_picture(seed, (720, 480)))) < 0.6


def test_flat_pictures_do_not_divide_by_zero():
    flat = grey_thumbnail(Image.new("RGB", (720, 480), "grey"))
    assert bursts.shift_similarity(flat, flat) <= 1.0
    assert bursts.shift_similarity(flat, grey_thumbnail(reframed())) < bursts.MIN_SIMILARITY


def test_only_shots_close_in_time_are_paired():
    images = [
        shot("a.jpg", reframed(), 0),
        shot("b.jpg", reframed(dx=30), 5),
        shot("c.jpg", reframed(dy=20), 6 + bursts.BURST_GAP + 1),  # same view, after a pause
        shot("d.jpg", make_picture(5, (720, 480)), 6),  # something else
    ]
    assert pair_names(bursts.burst_pairs(images)) == {("a.jpg", "b.jpg")}


def test_order_comes_from_capture_time_not_from_the_list():
    a, b = shot("a.jpg", reframed(), 10), shot("b.jpg", reframed(dx=10), 0)
    assert pair_names(bursts.burst_pairs([a, b])) == {("b.jpg", "a.jpg")}


def test_a_shot_that_differs_from_the_last_one_still_joins_the_burst_through_earlier_shots():
    images = [
        shot("a.jpg", reframed(), 0),
        shot("b.jpg", reframed(dx=10), 1),
        shot("blocked.jpg", make_picture(9, (720, 480)), 2),  # someone walked in front
        shot("c.jpg", reframed(dx=20), 3),
    ]
    assert ("b.jpg", "c.jpg") in pair_names(bursts.burst_pairs(images))
    assert ("a.jpg", "c.jpg") not in pair_names(bursts.burst_pairs(images, lookback=2))


def test_images_without_a_thumbnail_are_ignored():
    images = [shot("a.jpg", reframed(), 0), replace(shot("b.jpg", reframed(), 1), thumb=None)]
    assert bursts.burst_pairs(images) == []


def test_bursts_form_their_own_kind_of_group_and_keep_every_shot_without_ai():
    a, b = shot("a.jpg", reframed(), 0, phash=0), shot("b.jpg", reframed(dx=30), 3, phash=0xFFFF_FFFF)
    copy = replace(a, file=ImageFile(Path("copy.jpg"), 900, 0))
    pairs = bursts.burst_pairs([a, b])
    (group,) = build_groups([a, b, copy], burst_pairs=pairs)
    assert group.kind == "burst" and len(group.images) == 3
    assert group.suggested == {Path("copy.jpg")}  # only the true copy is suggested
    assert build_groups([a, b]) == []


def test_soft_links_never_make_a_group_span_more_than_the_limit():
    # Ten shots 20 s apart, each like the next: one chain, but over three minutes long.
    images = [shot(f"{index}.jpg", reframed(dx=index), index * 20, phash=1 << index) for index in range(10)]
    pairs = [(images[i].file.path, images[i + 1].file.path, 0.95) for i in range(9)]
    groups = build_groups(images, threshold=0, burst_pairs=pairs)
    spans = [max(image.time for image in group.images) - min(image.time for image in group.images) for group in groups]
    assert max(spans) <= bursts.SPAN_LIMIT
    assert sum(len(group.images) for group in groups) == 10 and len(groups) >= 2


def test_strongest_links_are_kept_when_the_span_limit_forces_a_choice():
    images = [shot(name, reframed(), at, phash=bit) for name, at, bit in (("a", 0, 1), ("b", 100, 2), ("c", 200, 4))]
    paths = [image.file.path for image in images]
    pairs = [(paths[0], paths[1], 0.86), (paths[1], paths[2], 0.99)]
    (group,) = build_groups(images, threshold=0, burst_pairs=pairs)
    assert {image.file.path.name for image in group.images} == {"b", "c"}


def test_hash_matches_ignore_the_span_limit():
    a, b = shot("a.jpg", reframed(), 0, phash=5), shot("b.jpg", reframed(), 10_000, phash=5)
    (group,) = build_groups([a, b])
    assert group.kind == "similar"


# --- scan, review and CLI ----------------------------------------------------


def test_scan_finds_bursts_among_real_files(tmp_path):
    for index, (dx, dy) in enumerate([(0, 0), (30, 10), (-20, 15)]):
        exif = Image.Exif()
        exif.get_ifd(0x8769)[0x9003] = f"2024:05:06 07:08:{10 + 2 * index:02d}"
        reframed(dx, dy).save(tmp_path / f"{index}.jpg", exif=exif)
    make_picture(7, (720, 480)).save(tmp_path / "other.jpg")
    result = run_scan([tmp_path])
    linked = {name for pair in pair_names(result.burst_pairs) for name in pair}
    assert linked == {"0.jpg", "1.jpg", "2.jpg"}


def test_scan_can_be_cancelled_while_matching_bursts(library, monkeypatch):
    events = []

    def cancel() -> bool:
        return bool(events) and events[-1][0] == "matching bursts"

    with pytest.raises(ScanCancelled):
        run_scan([library["root"]], progress=lambda *event: events.append(event), cancel=cancel)


def test_review_groups_bursts_unless_switched_off():
    a, b = shot("a.jpg", reframed(), 0, phash=0), shot("b.jpg", reframed(dx=30), 3, phash=0xFFFF_FFFF)
    session = ReviewSession()
    session.load(ScanResult([a, b], burst_pairs=bursts.burst_pairs([a, b])))
    session.regroup(2, use_ai=False, scene_similarity=0.9)
    assert [group.kind for group in session.groups] == ["burst"] and not session.marked
    session.regroup(2, use_ai=False, scene_similarity=0.9, use_bursts=False)
    assert session.groups == []


@pytest.mark.parametrize(("flag", "groups"), [((), "1 group,"), (("--no-bursts",), "0 groups")])
def test_cli_shows_bursts_unless_asked_not_to(monkeypatch, capsys, flag, groups):
    a, b = shot("a.jpg", reframed(), 0, phash=0), shot("b.jpg", reframed(dx=30), 3, phash=0xFFFF_FFFF)
    found = ScanResult([a, b], burst_pairs=bursts.burst_pairs([a, b]))
    monkeypatch.setattr(cli, "run_scan", lambda *_args, **_kwargs: found)
    monkeypatch.setattr("sys.argv", ["dupimg.core", "photos", "--no-cache", *flag])
    cli.main()
    output = capsys.readouterr().out
    assert groups in output
    if not flag:
        assert "Group 1: burst" in output
