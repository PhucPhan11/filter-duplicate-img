import io
import multiprocessing
import os
import shutil
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import datetime
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from conftest import make_picture
from dupimg.core.dedupe import actions, pipeline
from dupimg.core.imaging import decode
from dupimg.core.dedupe import cache as cache_module
from dupimg.core.imaging import scanner as scanner_module
from dupimg.core.dedupe.cache import HashCache, default_cache_path
from dupimg.core.dedupe.grouping import build_groups
from dupimg.core.imaging.decode import load_upright
from dupimg.core.imaging.hashing import HashedImage, hash_file, perceptual_hash
from dupimg.core.dedupe.keeper import rank
from dupimg.core.dedupe.pipeline import ScanCancelled, run_scan
from dupimg.core.imaging.scanner import ImageFile, scan
from dupimg.core.dedupe.structures import BKTree, hamming


def names(images) -> set[str]:
    return {image.file.path.name for image in images}


def fake(name: str, width=100, height=100, size=1000, mtime=0, sha=None, phash=0) -> HashedImage:
    return HashedImage(ImageFile(Path(name), size, mtime), sha, phash, width, height)


# --- scanner ---------------------------------------------------------------


def test_scan_finds_images_recursively_and_ignores_other_files(library):
    found = {file.path.name for file in scan([library["root"]])}
    assert found == {"base.png", "copy.png", "resized.png", "recompressed.jpg", "rotated.jpg", "other.png", "broken.jpg"}


def test_scan_overlapping_folders_yields_each_file_once(library):
    files = list(scan([library["root"], library["root"] / "sub"]))
    assert len(files) == len({file.path for file in files}) == 7


def test_scan_missing_folder_is_reported_not_raised(tmp_path):
    skipped = []
    assert list(scan([tmp_path / "nope"], skipped)) == []
    assert len(skipped) == 1


# --- hashing ---------------------------------------------------------------


def test_perceptual_hash_survives_resize_recompress_and_exif_rotation(library):
    base, width, height = perceptual_hash(library["base"])
    assert (width, height) == (640, 480)
    for variant in ("resized", "jpeg", "rotated"):
        assert hamming(base, perceptual_hash(library[variant])[0]) <= 6, variant
    assert hamming(base, perceptual_hash(library["other"])[0]) > 16


def test_exif_rotated_image_reports_upright_dimensions(library):
    assert perceptual_hash(library["rotated"])[1:] == (640, 480)


def test_hash_file_reports_errors_instead_of_raising(library):
    *_, error = hash_file(str(library["broken"]), need_sha=True)
    assert error


def test_raw_files_are_scanned_and_hashed_from_their_embedded_preview(library, monkeypatch):
    raw = library["root"] / "shot.ARW"
    raw.write_bytes(b"raw sensor data")
    assert raw in {file.path for file in scan([library["root"]])}

    # Stand in for LibRaw: the preview is the sideways JPEG, the sensor is bigger.
    preview = library["rotated"].read_bytes()
    monkeypatch.setattr(decode, "_raw_preview", lambda source: (io.BytesIO(preview), (6000, 4000)))
    for data in (None, raw.read_bytes()):
        phash, width, height = perceptual_hash(raw, data)
        assert (width, height) == (6000, 4000)
        assert hamming(phash, perceptual_hash(library["base"])[0]) <= 6


def test_keeper_prefers_raw_over_jpeg_of_same_resolution():
    assert rank([fake("a.jpg"), fake("a.arw")])[0].file.path.name == "a.arw"


# --- grouping --------------------------------------------------------------


def test_bktree_query_matches_brute_force():
    import random

    rng = random.Random(0)
    values = [rng.getrandbits(64) for _ in range(300)]
    values += [value ^ (1 << rng.randrange(64)) for value in values[:100]]
    tree = BKTree()
    for value in values:
        tree.add(value)
    for probe in values[:50]:
        expected = {value for value in values if hamming(probe, value) <= 4}
        assert set(tree.query(probe, 4)) == expected


def test_groups_from_real_files(library):
    result = run_scan([library["root"]])
    assert [path.name for path, _reason in result.skipped] == ["broken.jpg"]

    groups = build_groups(result.images)
    assert len(groups) == 1
    assert names(groups[0].images) == {"base.png", "copy.png", "resized.png", "recompressed.jpg", "rotated.jpg"}
    assert groups[0].kind == "similar"


def test_byte_identical_files_form_an_exact_group(library):
    result = run_scan([library["root"] / "sub", library["base"].parent])
    pair = [image for image in result.images if image.file.path.name in ("base.png", "copy.png")]
    groups = build_groups(pair, threshold=0)
    assert len(groups) == 1 and groups[0].kind == "exact" and groups[0].max_distance == 0


def test_threshold_controls_grouping():
    images = [fake("a", phash=0b0), fake("b", phash=0b111), fake("c", phash=0xFFFF_0000_0000)]
    assert build_groups(images, threshold=2) == []
    assert names(build_groups(images, threshold=3)[0].images) == {"a", "b"}


def test_groups_sorted_by_reclaimable_space():
    images = [
        fake("small1", size=10, phash=1),
        fake("small2", size=10, phash=1),
        fake("big1", size=5000, phash=0xFF00),
        fake("big2", size=5000, phash=0xFF00),
    ]
    groups = build_groups(images)
    assert [group.reclaimable for group in groups] == [5000, 10]


# --- keeper ----------------------------------------------------------------


def test_keeper_prefers_resolution_then_lossless_then_size_then_age():
    assert rank([fake("lo.png", 10, 10), fake("hi.jpg", 20, 20)])[0].file.path.name == "hi.jpg"
    assert rank([fake("a.jpg"), fake("a.png")])[0].file.path.name == "a.png"
    assert rank([fake("a.jpg", size=1), fake("b.jpg", size=2)])[0].file.path.name == "b.jpg"
    assert rank([fake("new.jpg", mtime=9), fake("old.jpg", mtime=1)])[0].file.path.name == "old.jpg"


def test_keeper_of_real_group_is_a_full_resolution_png(library):
    group = build_groups(run_scan([library["root"]]).images)[0]
    assert group.keeper.file.path.name in ("base.png", "copy.png")
    assert group.keeper.pixels == 640 * 480


# --- cache and pipeline ----------------------------------------------------


def test_second_scan_uses_cache_and_rehashes_only_changed_files(library, tmp_path, monkeypatch):
    calls = []
    real_hash_file = pipeline.hash_file
    monkeypatch.setattr(pipeline, "hash_file", lambda path, need_sha: calls.append(path) or real_hash_file(path, need_sha))

    with HashCache(tmp_path / "cache.db") as cache:
        first = run_scan([library["root"]], cache)
    assert len(calls) == 7

    calls.clear()
    with HashCache(tmp_path / "cache.db") as cache:
        second = run_scan([library["root"]], cache)
    assert [Path(path).name for path in calls] == ["broken.jpg"]  # failures are not cached
    assert sorted(second.images, key=str) == sorted(first.images, key=str)

    calls.clear()
    library["other"].write_bytes(library["jpeg"].read_bytes())
    with HashCache(tmp_path / "cache.db") as cache:
        run_scan([library["root"]], cache)
    # "other" changed, and "recompressed" now shares its size so needs a content hash.
    assert {Path(path).name for path in calls} == {"broken.jpg", "other.png", "recompressed.jpg"}


def test_worker_pool_gives_same_result_as_inline(library, monkeypatch):
    inline = run_scan([library["root"]])
    monkeypatch.setattr(pipeline, "_INLINE_LIMIT", 0)
    pooled = run_scan([library["root"]], workers=2)
    assert sorted(pooled.images, key=str) == sorted(inline.images, key=str)


def test_scan_reports_progress_and_can_be_cancelled(library):
    events = []
    run_scan([library["root"]], progress=lambda *event: events.append(event))
    assert ("hashing", 7, 7) in events
    assert events[-1] == ("matching bursts", 6, 6)  # every readable photo

    with pytest.raises(ScanCancelled):
        run_scan([library["root"]], cancel=lambda: True)


# --- actions ---------------------------------------------------------------


@pytest.fixture
def trashed(monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "send2trash", sent.append)
    return sent


def test_remove_sends_only_selected_files_to_recycle_bin(library, trashed):
    group = build_groups(run_scan([library["root"]]).images)[0]
    remove = {library["resized"], library["jpeg"]}
    result = actions.remove_from_groups([group], remove)
    assert set(result.trashed) == remove and not result.failed
    assert set(trashed) == {str(path) for path in remove}


def test_remove_refuses_to_take_every_file_in_a_group(library, trashed):
    group = build_groups(run_scan([library["root"]]).images)[0]
    everything = {image.file.path for image in group.images}
    result = actions.remove_from_groups([group], everything)
    assert not trashed and not result.trashed
    assert {path for path, _reason in result.failed} == everything


def test_remove_refuses_when_the_kept_files_are_gone(library, trashed):
    pair = [image for image in run_scan([library["root"]]).images if image.file.path.name in ("base.png", "copy.png")]
    group = build_groups(pair)[0]
    library["base"].unlink()
    result = actions.remove_from_groups([group], {library["copy"]})
    assert not trashed and len(result.failed) == 1


def test_remove_skips_files_changed_or_deleted_since_the_scan(library, trashed):
    group = build_groups(run_scan([library["root"]]).images)[0]
    library["resized"].write_bytes(b"changed")
    library["jpeg"].unlink()
    result = actions.remove_from_groups([group], {library["resized"], library["jpeg"], library["rotated"]})
    assert result.trashed == [library["rotated"]]
    assert {path.name: reason for path, reason in result.failed} == {
        "resized.png": "file changed since the scan",
        "recompressed.jpg": "file no longer exists",
    }


def test_recycle_bin_errors_are_reported_and_other_files_still_go(library, monkeypatch):
    sent = []

    def flaky_bin(path: str) -> None:
        if path == str(library["resized"]):
            raise PermissionError("file is open in another program")
        if path == str(library["jpeg"]):
            raise OSError  # some platforms give no message
        sent.append(path)

    monkeypatch.setattr(actions, "send2trash", flaky_bin)
    group = build_groups(run_scan([library["root"]]).images)[0]
    result = actions.remove_from_groups([group], {library["resized"], library["jpeg"], library["rotated"]})
    assert sent == [str(library["rotated"])] and result.trashed == [library["rotated"]]
    assert dict(result.failed) == {library["resized"]: "file is open in another program", library["jpeg"]: "OSError"}


def test_single_files_go_to_the_recycle_bin_unless_they_changed(library, trashed, monkeypatch):
    files = {name: scanner_module.ImageFile(library[name], library[name].stat().st_size, library[name].stat().st_mtime_ns) for name in ("other", "base", "jpeg")}
    images = [HashedImage(file, None, 0, 1, 1) for file in files.values()]
    library["jpeg"].write_bytes(b"changed")
    result = actions.remove_files(images, {library["other"], library["jpeg"]})
    assert trashed == [str(library["other"])] and result.trashed == [library["other"]]
    assert [path for path, _reason in result.failed] == [library["jpeg"]]

    monkeypatch.setattr(actions, "send2trash", lambda _path: (_ for _ in ()).throw(OSError("in use")))
    failed = actions.remove_files(images, {library["base"]}).failed
    assert failed == [(library["base"], "in use")]


def test_one_unsafe_group_does_not_block_the_others(library, trashed):
    pictures = {name: library["root"] / name for name in ("second.png", "second_copy.png", "third.png", "third_copy.png")}
    for seed, name in ((7, "second"), (8, "third")):
        make_picture(seed).save(pictures[f"{name}.png"])
        shutil.copy2(pictures[f"{name}.png"], pictures[f"{name}_copy.png"])
    groups = build_groups(run_scan([library["root"]]).images)
    assert len(groups) == 3
    unsafe = {pictures["second.png"], pictures["second_copy.png"]}
    result = actions.remove_from_groups(groups, unsafe | {pictures["third_copy.png"]})  # nothing marked in the last group
    assert trashed == [str(pictures["third_copy.png"])] and result.trashed == [pictures["third_copy.png"]]
    assert {path for path, _reason in result.failed} == unsafe


def test_remove_refuses_when_the_only_kept_file_was_replaced_since_the_scan(library, trashed):
    pair = [image for image in run_scan([library["root"]]).images if image.file.path.name in ("base.png", "copy.png")]
    group = build_groups(pair)[0]
    make_picture(99).save(library["base"])  # same name, another picture: copy.png is now the last copy
    result = actions.remove_from_groups([group], {library["copy"]})
    assert not trashed and not result.trashed
    assert [path for path, _reason in result.failed] == [library["copy"]]


@pytest.mark.parametrize("replaced", ["base", "copy"], ids=["kept file", "file to remove"])
def test_remove_notices_a_replacement_of_exactly_the_same_size(library, trashed, replaced):
    pair = [image for image in run_scan([library["root"]]).images if image.file.path.name in ("base.png", "copy.png")]
    group = build_groups(pair)[0]
    path = library[replaced]
    before = path.stat()
    path.write_bytes(bytes(before.st_size))
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000_000))
    result = actions.remove_from_groups([group], {library["copy"]})
    assert not trashed and [failed for failed, _reason in result.failed] == [library["copy"]]


def test_remove_goes_ahead_while_one_kept_file_is_unchanged(library, trashed):
    group = build_groups(run_scan([library["root"]]).images)[0]
    make_picture(99).save(library["base"])
    result = actions.remove_from_groups([group], {library["resized"]})
    assert result.trashed == [library["resized"]] and not result.failed


# --- scanner edge cases ----------------------------------------------------


def test_file_deleted_during_the_scan_is_reported_and_the_rest_are_found(library, monkeypatch):
    real_walk = scanner_module.os.walk

    def walk_with_ghost(folder, **kwargs):
        for root, dirs, files in real_walk(folder, **kwargs):
            yield root, dirs, ["deleted.png", *files]

    monkeypatch.setattr(scanner_module.os, "walk", walk_with_ghost)
    skipped = []
    assert len(list(scan([library["root"]], skipped))) == 7
    assert {path for path, _reason in skipped} == {library["root"] / "deleted.png", library["root"] / "sub" / "deleted.png"}
    assert len(list(scan([library["root"]]))) == 7  # callers may ignore skipped files


def test_missing_folder_is_ignored_when_the_caller_does_not_collect_skipped_files(tmp_path):
    assert list(scan([tmp_path / "nope"])) == []


# --- decoding --------------------------------------------------------------


def fake_raw(thumb, flip: int = 0):
    """Stand in for LibRaw opening a 6000 x 4000 sensor; `thumb` is a preview or the error it raises."""

    class Raw:
        sizes = SimpleNamespace(width=6000, height=4000, flip=flip)

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def extract_thumb(self):
            if isinstance(thumb, Exception):
                raise thumb
            return thumb

        def postprocess(self, half_size):
            return as_array(make_picture(1))

    return lambda _source: Raw()


def as_array(image: Image.Image):
    return pytest.importorskip("numpy").asarray(image)


def jpeg_bytes(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90)
    return out.getvalue()


@pytest.mark.parametrize("flip", [0, 3, 5, 6])
def test_raw_reports_its_upright_sensor_size(tmp_path, monkeypatch, flip):
    thumb = SimpleNamespace(format=decode.rawpy.ThumbFormat.JPEG, data=jpeg_bytes(make_picture(1)))
    monkeypatch.setattr(decode.rawpy, "imread", fake_raw(thumb, flip))
    assert perceptual_hash(tmp_path / "a.arw")[1:] == ((4000, 6000) if flip in (5, 6) else (6000, 4000))


@pytest.mark.parametrize("preview", ["jpeg", "bitmap", "none", "unsupported"])
def test_raw_matches_its_jpeg_whatever_kind_of_preview_it_has(library, monkeypatch, preview):
    if preview == "jpeg":
        thumb = SimpleNamespace(format=decode.rawpy.ThumbFormat.JPEG, data=jpeg_bytes(make_picture(1)))
    elif preview == "bitmap":
        thumb = SimpleNamespace(format=decode.rawpy.ThumbFormat.BITMAP, data=as_array(make_picture(1)))
    elif preview == "none":
        thumb = decode.rawpy.LibRawNoThumbnailError()
    else:
        thumb = decode.rawpy.LibRawUnsupportedThumbnailError()
    monkeypatch.setattr(decode.rawpy, "imread", fake_raw(thumb))
    phash, width, height = perceptual_hash(library["root"] / "a.arw")
    assert (width, height) == (6000, 4000)
    assert hamming(phash, perceptual_hash(library["jpeg"])[0]) <= 6


def test_heic_photo_matches_the_same_picture_as_png(library):
    pytest.importorskip("pillow_heif")
    heic = library["root"] / "photo.heic"
    make_picture(1).save(heic, format="HEIF", quality=90)
    phash, width, height = perceptual_hash(heic)
    assert (width, height) == (640, 480)
    assert hamming(phash, perceptual_hash(library["base"])[0]) <= 6


@pytest.mark.parametrize(
    ("original", "modified", "expected"),
    [
        ("2024:05:06 07:08:09", "2025:01:01 00:00:00", datetime(2024, 5, 6, 7, 8, 9)),
        (None, "2025:01:01 00:00:00", datetime(2025, 1, 1)),
        ("2024:05:06 07:08:09\x00", None, datetime(2024, 5, 6, 7, 8, 9)),
        ("0000:00:00 00:00:00", None, None),  # written by cameras whose clock was never set
        (None, None, None),
    ],
)
def test_capture_time_comes_from_exif_and_ignores_invalid_dates(tmp_path, original, modified, expected):
    exif = Image.Exif()
    if modified:
        exif[0x0132] = modified
    if original:
        exif.get_ifd(0x8769)[0x9003] = original
    make_picture(1).save(tmp_path / "a.jpg", exif=exif)
    taken_at = load_upright(tmp_path / "a.jpg")[0].info["taken_at"]
    assert taken_at == (expected.timestamp() if expected else None)


# --- grouping edge cases ---------------------------------------------------


def test_chained_matches_form_one_group_even_when_its_ends_differ_too_much():
    images = [fake("a", phash=0), fake("b", phash=0b111), fake("c", phash=0b111111)]
    groups = build_groups(images, threshold=3)
    assert len(groups) == 1 and names(groups[0].images) == {"a", "b", "c"}
    assert groups[0].max_distance == 6


def test_threshold_zero_groups_different_files_that_look_the_same():
    (group,) = build_groups([fake("a", phash=5, sha="x"), fake("b", phash=5, sha="y"), fake("c", phash=4)], threshold=0)
    assert names(group.images) == {"a", "b"} and group.kind == "similar"


@pytest.mark.parametrize("shas", [("x", None), (None, None), ("x", "x", "y")])
def test_group_is_exact_only_when_every_file_has_the_same_known_content(shas):
    (group,) = build_groups([fake(str(index), phash=1, sha=sha) for index, sha in enumerate(shas)])
    assert group.kind == "similar"


def test_very_large_group_reports_a_bounded_distance():
    # All 256 eight-bit values chain together one bit at a time; the true widest gap is 8 bits.
    (group,) = build_groups([fake(str(phash), phash=phash) for phash in range(256)], threshold=1)
    assert len(group.images) == 256
    assert 4 <= group.max_distance <= 8  # measured from one hash, so at least half the true gap


def test_bktree_handles_no_values_and_repeated_values():
    tree = BKTree()
    assert tree.query(1, 64) == []
    for value in (1, 1, 3, 1):
        tree.add(value)
    assert sorted(tree.query(1, 64)) == [1, 3]


# --- cache edge cases ------------------------------------------------------


@pytest.mark.parametrize("phash", [0, 1, 1 << 63, (1 << 64) - 1])
def test_cache_keeps_every_bit_of_a_64_bit_hash(tmp_path, phash):
    image = fake("a.jpg", phash=phash)
    with HashCache(tmp_path / "cache.db") as cache:
        cache.put(image)
    with HashCache(tmp_path / "cache.db") as cache:
        assert cache.get(image.file) == image


@pytest.mark.parametrize("changed", [{"size": 1001}, {"mtime": 1}])
def test_cache_ignores_a_file_whose_size_or_time_changed(tmp_path, changed):
    with HashCache(tmp_path / "cache.db") as cache:
        cache.put(fake("a.jpg"))
        assert cache.get(fake("a.jpg").file)
        assert cache.get(fake("a.jpg", **changed).file) is None


def test_default_cache_is_under_localappdata_or_else_the_home_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    with HashCache():
        assert (tmp_path / "local" / "dupimg" / "cache.db").is_file()
    monkeypatch.delenv("LOCALAPPDATA")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert default_cache_path() == tmp_path / ".cache" / "dupimg" / "cache.db"


def test_broken_cache_is_set_aside_and_replaced_by_a_working_one(tmp_path):
    path = tmp_path / "cache.db"
    # SQLite itself deletes a journal it could replay, but leaves one that starts with zeros.
    journal_start = bytes(512)
    for broken in (b"first broken file" * 100, b"second broken file" * 100):
        path.write_bytes(broken)
        (tmp_path / "cache.db-journal").write_bytes(journal_start + broken)
        with HashCache(path) as cache:
            cache.put(fake("a.jpg", phash=7))
        with HashCache(path) as cache:
            assert cache.get(fake("a.jpg").file).phash == 7
    kept = {file.read_bytes() for file in tmp_path.iterdir() if file != path}
    for broken in (b"first broken file" * 100, b"second broken file" * 100):
        assert {broken, journal_start + broken} <= kept  # nothing is deleted or overwritten


def test_broken_cache_without_a_journal_is_set_aside(tmp_path):
    path = tmp_path / "cache.db"
    path.write_bytes(b"broken" * 100)
    with HashCache(path) as cache:
        cache.put(fake("a.jpg", phash=7))
        assert cache.get(fake("a.jpg").file).phash == 7
    assert (tmp_path / "cache.db.broken-1").read_bytes() == b"broken" * 100
    assert len(list(tmp_path.iterdir())) == 2


def test_locked_cache_is_reported_and_left_in_place(tmp_path, monkeypatch):
    path = tmp_path / "cache.db"
    with HashCache(path) as cache:
        cache.put(fake("a.jpg", phash=7))
    monkeypatch.setattr(cache_module.sqlite3, "connect", partial(sqlite3.connect, timeout=0))
    other_program = sqlite3.connect(path)
    other_program.execute("BEGIN EXCLUSIVE")
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        HashCache(path)
    other_program.close()
    assert [file.name for file in tmp_path.iterdir()] == ["cache.db"]
    with HashCache(path) as cache:
        assert cache.get(fake("a.jpg").file).phash == 7


# --- pipeline edge cases ---------------------------------------------------


def saved_hashes(path: Path) -> int:
    """Rows another program can see, so only committed work counts."""
    db = sqlite3.connect(path)
    try:
        return db.execute("SELECT COUNT(*) FROM files").fetchone()[0]
    finally:
        db.close()


def test_cancelled_scan_keeps_the_hashes_it_finished(library, tmp_path):
    library["broken"].unlink()
    hashed = []  # the first hash is saved at once, so stop after the second
    with HashCache(tmp_path / "cache.db") as cache:
        with pytest.raises(ScanCancelled):
            run_scan(
                [library["root"]],
                cache,
                progress=lambda phase, done, _total: phase == "hashing" and done and hashed.append(done),
                cancel=lambda: len(hashed) == 2,
            )
        assert hashed == [1, 2] and saved_hashes(tmp_path / "cache.db") == 2


def test_long_scan_saves_its_work_along_the_way(library, tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "_COMMIT_EVERY", 2)
    saved = []
    with HashCache(tmp_path / "cache.db") as cache:
        run_scan(
            [library["root"]],
            cache,
            progress=lambda phase, *_: phase == "hashing" and saved.append(saved_hashes(tmp_path / "cache.db")),
        )
    assert 0 < saved[-2] < 6  # some hashes were already safe before the last file


def test_folder_with_many_files_reports_progress_while_scanning(tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "_INLINE_LIMIT", 1000)
    for index in range(201):
        (tmp_path / f"{index}.jpg").write_bytes(b"broken")
    events = []
    result = run_scan([tmp_path], progress=lambda *event: events.append(event))
    assert events[0] == ("scanning", 200, 0) and events[-1] == ("hashing", 201, 201)  # nothing to match
    assert len(result.skipped) == 201 and not result.images


def test_worker_pool_reports_unreadable_files(library, monkeypatch):
    monkeypatch.setattr(pipeline, "_INLINE_LIMIT", 0)
    result = run_scan([library["root"]], workers=1)
    assert [path for path, _reason in result.skipped] == [library["broken"]]
    assert len(result.images) == 6


def test_cancelling_the_worker_pool_keeps_finished_hashes_and_stops_its_processes(library, tmp_path, monkeypatch):
    monkeypatch.setattr(pipeline, "_INLINE_LIMIT", 0)
    library["broken"].unlink()
    hashed = []
    with HashCache(tmp_path / "cache.db") as cache:
        with pytest.raises(ScanCancelled):
            run_scan(
                [library["root"]],
                cache,
                progress=lambda phase, done, _total: phase == "hashing" and done and hashed.append(done),
                cancel=lambda: len(hashed) == 2,
                workers=1,
            )
        assert hashed == [1, 2] and saved_hashes(tmp_path / "cache.db") == 2
    assert multiprocessing.active_children() == []


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows limits a pool to 61 processes")
@pytest.mark.parametrize(
    ("cpus", "workers", "expected"), [(128, None, 61), (4, 100, 61), (8, None, 7), (8, 2, 2), (1, None, 1), (None, None, 1)]
)
def test_worker_count_fits_the_computer_and_the_windows_limit(library, monkeypatch, cpus, workers, expected):
    asked = []

    class Pool(ProcessPoolExecutor):
        def __init__(self, max_workers):
            asked.append(max_workers)
            # Start one process, but let Windows' own limit reject a number that is too high.
            super().__init__(max_workers=max_workers if max_workers > 61 else 1)

    monkeypatch.setattr(pipeline, "_INLINE_LIMIT", 0)
    monkeypatch.setattr(pipeline, "ProcessPoolExecutor", Pool)
    monkeypatch.setattr(pipeline.os, "cpu_count", lambda: cpus)
    assert len(run_scan([library["root"] / "sub"], workers=workers).images) == 2
    assert asked == [expected]


@pytest.mark.parametrize(("tags", "fraction"), [({0x9291: "25"}, 0.25), ({0x9290: "5"}, 0.5), ({0x9291: "x"}, 0.0), ({}, 0.0)])
def test_capture_time_keeps_fractions_of_a_second(tmp_path, tags, fraction):
    exif = Image.Exif()
    ifd = exif.get_ifd(0x8769)
    ifd[0x9003] = "2024:05:06 07:08:09"
    ifd.update(tags)
    make_picture(1).save(tmp_path / "a.jpg", exif=exif)
    taken_at = load_upright(tmp_path / "a.jpg")[0].info["taken_at"]
    assert taken_at == pytest.approx(datetime(2024, 5, 6, 7, 8, 9).timestamp() + fraction, abs=1e-6)


def test_hash_file_reports_capture_time_and_a_small_grey_thumbnail(tmp_path):
    exif = Image.Exif()
    exif.get_ifd(0x8769)[0x9003] = "2024:05:06 07:08:09"
    make_picture(1).save(tmp_path / "a.jpg", exif=exif)
    make_picture(1).save(tmp_path / "b.png")
    _path, _sha, _phash, _w, _h, taken_at, thumb, error = hash_file(str(tmp_path / "a.jpg"), need_sha=False)
    assert error is None and taken_at == datetime(2024, 5, 6, 7, 8, 9).timestamp()
    assert len(thumb) == 96 * 64
    assert hash_file(str(tmp_path / "b.png"), need_sha=True)[5] is None


def test_image_time_is_the_capture_time_or_else_the_file_time():
    assert fake("a", mtime=3_000_000_000).time == 3.0
    assert replace(fake("a", mtime=3_000_000_000), taken_at=7.5).time == 7.5


def test_cache_keeps_capture_time_and_thumbnail(tmp_path):
    image = replace(fake("a.jpg"), taken_at=12.25, thumb=bytes(range(256)) * 24)
    with HashCache(tmp_path / "cache.db") as cache:
        cache.put(image)
    with HashCache(tmp_path / "cache.db") as cache:
        cached = cache.get(image.file)
    assert (cached.taken_at, cached.thumb) == (12.25, image.thumb)


def test_cache_from_an_older_version_is_upgraded_and_its_files_hashed_again(library, tmp_path, monkeypatch):
    db = sqlite3.connect(tmp_path / "cache.db")
    db.execute(
        "CREATE TABLE files (path TEXT PRIMARY KEY, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL,"
        " sha256 TEXT, phash TEXT NOT NULL, width INTEGER NOT NULL, height INTEGER NOT NULL)"
    )
    stat = library["other"].stat()
    db.execute("INSERT INTO files VALUES (?, ?, ?, NULL, '0', 1, 1)", (str(library["other"]), stat.st_size, stat.st_mtime_ns))
    db.commit()
    db.close()
    calls = []
    real_hash_file = pipeline.hash_file
    monkeypatch.setattr(pipeline, "hash_file", lambda path, need_sha: calls.append(path) or real_hash_file(path, need_sha))
    with HashCache(tmp_path / "cache.db") as cache:
        result = run_scan([library["other"].parent], cache)
    assert str(library["other"]) in calls
    (other,) = [image for image in result.images if image.file.path == library["other"]]
    assert other.thumb and other.phash != 0
