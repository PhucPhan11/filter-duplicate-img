import sqlite3
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image, ImageFilter

from dupimg.core.ai.analysis import Analysis, reasons, scores
from dupimg.core.dedupe.cache import HashCache
from dupimg.core.dedupe.grouping import build_groups
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.keeper import rank, suggested_removals
from dupimg.core.imaging.scanner import ImageFile

from conftest import make_picture

np = pytest.importorskip("numpy")
pytest.importorskip("onnxruntime")

from dupimg.core.ai import analyzer, embedding, models, quality, scenes  # noqa: E402
from dupimg.core.dedupe import pipeline  # noqa: E402


def names(images) -> list[str]:
    return [image.file.path.name for image in images]


def vector(seed: int, noise: float = 0.0, base: int | None = None) -> np.ndarray:
    rng = np.random.default_rng(seed)
    v = np.random.default_rng(base).normal(size=512) if base is not None else rng.normal(size=512)
    v = v + noise * rng.normal(size=512)
    return v / np.linalg.norm(v)


def analysis(sharpness=100.0, aesthetic=5.0, faces=0, eyes_closed=0.0, highlights=0.0, shadows=0.0, taken_at=0.0, embedding=None) -> Analysis:
    if embedding is None:
        embedding = vector(0)
    return Analysis(embedding.astype("<f2").tobytes(), sharpness, highlights, shadows, aesthetic, faces, eyes_closed, taken_at)


def fake(name: str, phash=0, width=100, height=100, size=1000, sha=None, **analysis_fields) -> HashedImage:
    found = analysis(**analysis_fields) if analysis_fields else None
    return HashedImage(ImageFile(Path(name), size, 0), sha, phash, width, height, found)


# --- quality measures ------------------------------------------------------


def test_sharpness_drops_when_the_picture_is_blurred():
    picture = make_picture(1)
    sharp = quality.sharpness(quality.grey(picture))
    blurred = quality.sharpness(quality.grey(picture.filter(ImageFilter.GaussianBlur(4))))
    assert blurred < sharp / 4


def test_exposure_measures_clipped_highlights_and_shadows():
    half = Image.new("L", (100, 100), 128)
    half.paste(255, (0, 0, 100, 50))
    highlights, shadows = quality.exposure(quality.grey(half))
    assert highlights == pytest.approx(0.5) and shadows == 0


def test_aesthetic_head_ships_with_the_package_and_is_a_weighted_sum_plus_bias():
    head = np.load(models.AESTHETIC_WEIGHTS)
    assert head.shape == (embedding.DIMENSIONS + 1,)
    weights, bias = head[:-1], head[-1]
    liked = weights / np.linalg.norm(weights)
    best, neutral, worst = quality.aesthetic(np.stack([liked, np.zeros_like(liked), -liked]))
    assert neutral == pytest.approx(bias)
    assert best - neutral == pytest.approx(np.linalg.norm(weights), rel=1e-4)
    assert neutral - worst == pytest.approx(np.linalg.norm(weights), rel=1e-4)


def test_sharpness_is_judged_on_the_faces_when_there_are_any():
    picture = make_picture(1)
    face = (100, 100, 300, 300)
    soft_face = picture.copy()
    soft_face.paste(picture.crop(face).filter(ImageFilter.GaussianBlur(8)), face[:2])
    assert quality.sharpness(quality.grey(soft_face), [face]) < quality.sharpness(quality.grey(picture), [face]) / 4


def test_sharp_subject_on_a_soft_background_counts_as_sharp():
    picture = make_picture(1)
    subject = (160, 120, 480, 360)
    portrait = picture.filter(ImageFilter.GaussianBlur(8))
    all_soft = quality.sharpness(quality.grey(portrait))
    portrait.paste(picture.crop(subject), subject[:2])
    assert quality.sharpness(quality.grey(portrait)) > all_soft * 4


@pytest.mark.parametrize("size", [(1, 1), (2, 50), (50, 2), (5, 5)])
def test_images_too_small_to_measure_have_no_sharpness(size):
    assert quality.sharpness(quality.grey(make_picture(1).resize(size))) == 0.0


# --- scoring and the keeper ------------------------------------------------


def test_scores_penalise_blur_closed_eyes_and_clipping():
    good = analysis()
    for flawed in (analysis(sharpness=20), analysis(faces=1, eyes_closed=0.9), analysis(highlights=0.4), analysis(shadows=0.4)):
        better, worse = scores([good, flawed])
        assert better > worse
    assert reasons(analysis(sharpness=20), 100) == ["blurry"]
    assert reasons(analysis(faces=2, eyes_closed=0.8), 100) == ["eyes closed"]


def test_keeper_without_analysis_is_unchanged():
    images = [fake("lo.png", width=10, height=10), fake("hi.jpg", width=20, height=20)]
    assert names(rank(images)) == ["hi.jpg", "lo.png"]


def test_keeper_prefers_the_shot_with_open_eyes():
    closed = fake("closed.jpg", phash=0, width=200, height=200, faces=1, eyes_closed=0.9)
    opened = fake("open.jpg", phash=0xFFFF, faces=1, eyes_closed=0.05)
    assert names(rank([closed, opened])) == ["open.jpg", "closed.jpg"]


def test_raw_stays_ahead_of_its_own_jpeg_when_their_shot_wins():
    raw = fake("a.arw", phash=0, sharpness=50, aesthetic=6)
    jpeg = fake("a.jpg", phash=1, sharpness=100, aesthetic=6)
    blurry = fake("b.jpg", phash=0xFFFF, sharpness=10, aesthetic=6)
    assert names(rank([blurry, jpeg, raw])) == ["a.arw", "a.jpg", "b.jpg"]


def test_same_scene_suggestions_keep_good_shots_and_drop_flawed_ones():
    keeper = fake("best.arw", phash=0, aesthetic=6)
    keeper_copy = fake("best.jpg", phash=1, aesthetic=6)
    also_good = fake("good.jpg", phash=0xFF00, aesthetic=5.8)
    blurry = fake("blurry.jpg", phash=0xFF_0000, aesthetic=6, sharpness=10)
    ranked = rank([blurry, also_good, keeper_copy, keeper])
    assert names(ranked)[0] == "best.arw"
    assert {path.name for path in suggested_removals(ranked, same_scene=True)} == {"best.jpg", "blurry.jpg"}
    assert {path.name for path in suggested_removals(ranked, same_scene=False)} == {"best.jpg", "good.jpg", "blurry.jpg"}


# --- same-scene grouping ---------------------------------------------------


def test_scene_pairs_link_groups_that_hashes_miss():
    a, b, c = fake("a.jpg", phash=0, aesthetic=6), fake("b.jpg", phash=0xFFFF_FFFF), fake("c.jpg", phash=0xFFFF_0000_0000_0000)
    pairs = [(a.file.path, b.file.path, 0.95)]
    assert build_groups([a, b, c], threshold=4) == []
    groups = build_groups([a, b, c], threshold=4, scene_pairs=pairs, scene_similarity=0.92)
    assert len(groups) == 1 and groups[0].kind == "scene" and names(groups[0].images) == ["a.jpg", "b.jpg"]
    assert build_groups([a, b, c], threshold=4, scene_pairs=pairs, scene_similarity=0.96) == []


def test_hash_only_groups_stay_similar_even_with_scene_pairs():
    a, b = fake("a.jpg", phash=0), fake("b.jpg", phash=1)
    groups = build_groups([a, b], threshold=4, scene_pairs=[(a.file.path, b.file.path, 0.99)])
    assert groups[0].kind == "similar"
    assert groups[0].keeper == a and groups[0].suggested == {b.file.path}


def test_scene_pairs_need_similar_looks_and_nearby_capture_times():
    base = vector(1)
    images = [
        fake("a.jpg", embedding=base, taken_at=0),
        fake("b.jpg", embedding=vector(2, noise=0.2, base=1), taken_at=30),  # same scene, 30 s later
        fake("c.jpg", embedding=vector(3, noise=0.2, base=1), taken_at=3600),  # same view, an hour later
        fake("d.jpg", embedding=vector(4), taken_at=10),  # something else
    ]
    pairs = scenes.scene_pairs(images, min_similarity=0.9)
    assert [(a.name, b.name) for a, b, _sim in pairs] == [("a.jpg", "b.jpg")]
    assert pairs[0][2] > 0.95


@pytest.mark.parametrize(("seconds", "linked"), [(scenes.SCENE_WINDOW, True), (scenes.SCENE_WINDOW + 1, False)])
def test_scene_window_includes_its_last_second(seconds, linked):
    images = [fake("a.jpg", taken_at=1000), fake("b.jpg", taken_at=1000 + seconds)]
    assert bool(scenes.scene_pairs(images)) is linked


def test_each_photo_is_linked_to_its_closest_neighbours_only(monkeypatch):
    monkeypatch.setattr(scenes, "_MAX_NEIGHBOURS", 2)
    first = vector(1)
    others = {name: vector(seed, noise=noise, base=1) for seed, (name, noise) in enumerate({"far": 0.4, "near": 0.1, "mid": 0.2}.items(), 2)}
    images = [fake("first", embedding=first), *(fake(name, embedding=v) for name, v in others.items())]
    pairs = scenes.scene_pairs(images)
    assert {b.name for a, b, _sim in pairs if a.name == "first"} == {"near", "mid"}


def test_scene_pairs_are_the_same_however_the_work_is_split(monkeypatch):
    images = [fake(f"{index}.jpg", embedding=vector(index, noise=0.2, base=index % 2 + 100)) for index in range(7)]
    whole = [(a.name, b.name) for a, b, _sim in scenes.scene_pairs(images)]
    monkeypatch.setattr(scenes, "_BLOCK", 2)
    assert [(a.name, b.name) for a, b, _sim in scenes.scene_pairs(images)] == whole
    assert len(whole) == 9  # 4 photos of one view (6 pairs) and 3 of the other (3 pairs)


def test_scene_pairs_need_two_analysed_photos():
    analysed, unknown = fake("a.jpg", aesthetic=5), fake("b.jpg")
    assert scenes.scene_pairs([]) == scenes.scene_pairs([analysed, unknown]) == []


# --- embeddings ------------------------------------------------------------


def test_preprocess_keeps_the_centre_of_a_wide_or_tall_photo():
    wide = Image.new("RGB", (900, 300), "blue")
    wide.paste("white", (300, 0, 600, 300))
    white = (1 - embedding._MEAN) / embedding._STD
    for photo in (wide, wide.transpose(Image.Transpose.ROTATE_90)):
        pixels = embedding.preprocess(photo)
        assert pixels.shape == (3, 224, 224)
        np.testing.assert_allclose(pixels[:, 112, 112], white, rtol=1e-5)
        np.testing.assert_allclose(pixels[:, 20:-20, 20:-20].mean(axis=(1, 2)), white, rtol=1e-3)  # no blue edges


@pytest.mark.parametrize(("mode", "size"), [("L", (1, 1)), ("RGBA", (2000, 3)), ("P", (3, 500))])
def test_preprocess_accepts_any_colour_mode_and_shape(mode, size):
    pixels = embedding.preprocess(Image.new(mode, size))
    assert pixels.shape == (3, 224, 224) and np.isfinite(pixels).all()


class QuantisedSession:
    """Like the real quantised model, rounds its input by the largest value in the whole batch."""

    started = 0

    def __init__(self, _path, providers):
        type(self).started += 1

    def run(self, _outputs, feeds):
        pixels = feeds["pixel_values"]
        step = np.abs(pixels).max() / 8
        return [(np.round(pixels / step) * step)[:, :, ::8, ::8].reshape(len(pixels), -1)[:, : embedding.DIMENSIONS]]


def test_embedding_does_not_depend_on_the_other_photos_in_the_batch(monkeypatch):
    monkeypatch.setattr(embedding.ort, "InferenceSession", QuantisedSession)
    monkeypatch.setattr(QuantisedSession, "started", 0)
    embedder = embedding.Embedder()
    photo, darker = make_picture(1), Image.eval(make_picture(2), lambda value: value // 8)
    white = Image.new("RGB", (300, 300), "white")
    alone = embedder.embed([darker])
    np.testing.assert_array_equal(embedder.embed([white, darker, photo])[1:2], alone)
    np.testing.assert_allclose(np.linalg.norm(embedder.embed([white, darker, photo]), axis=1), 1, rtol=1e-5)
    assert QuantisedSession.started == 1  # loading the model is slow, so it happens once


def test_embedding_no_photos_does_not_need_the_model():
    assert embedding.Embedder().embed([]).shape == (0, embedding.DIMENSIONS)


# --- faces -----------------------------------------------------------------


def face(left, top, right, bottom, blink_left=0.0, blink_right=0.0):
    """Landmarks and blendshapes for one face; positions are shares of the photo."""
    landmarks = [SimpleNamespace(x=left, y=top), SimpleNamespace(x=right, y=bottom)]
    blinks = {"eyeBlinkLeft": blink_left, "eyeBlinkRight": blink_right}
    return landmarks, [SimpleNamespace(category_name=name, score=score) for name, score in blinks.items()]


class Landmarker:
    def __init__(self, faces):
        self._faces, self.closed = faces, False

    def detect(self, _image):
        assert not self.closed, "used after close"
        return SimpleNamespace(face_landmarks=[f[0] for f in self._faces], face_blendshapes=[f[1] for f in self._faces])

    def close(self):
        self.closed = True


def find_faces(monkeypatch, *faces, size=(200, 100)) -> quality.Faces:
    pytest.importorskip("mediapipe")
    monkeypatch.setattr(quality, "_create_landmarker", lambda: Landmarker(faces))
    return quality.FaceFinder().find(Image.new("RGB", size))


def test_the_most_closed_eyes_count_and_a_wink_is_half_closed(monkeypatch):
    found = find_faces(monkeypatch, face(0.125, 0.25, 0.25, 0.5), face(0.5, 0.25, 0.75, 0.5, blink_left=1.0))
    assert found.count == 2 and found.eyes_closed == pytest.approx(0.5)
    assert found.boxes == [(25, 25, 51, 51), (100, 25, 151, 51)]


def test_face_cut_off_by_the_edge_is_clipped_to_the_photo(monkeypatch):
    assert find_faces(monkeypatch, face(-0.2, -0.1, 1.3, 1.2)).boxes == [(0, 0, 200, 100)]


@pytest.mark.parametrize("ignored", [face(0.5, 0.1, 0.53, 0.5, 1, 1), face(0.1, 0.5, 0.5, 0.5, 1, 1), face(1.1, 0.1, 1.5, 0.5, 1, 1)])
def test_tiny_or_out_of_frame_faces_do_not_count_as_closed_eyes(monkeypatch, ignored):
    assert find_faces(monkeypatch, ignored) == quality.Faces(0, 0.0, [])


def test_face_finder_can_be_closed_twice_and_used_again(monkeypatch):
    pytest.importorskip("mediapipe")
    created = []
    monkeypatch.setattr(quality, "_create_landmarker", lambda: created.append(Landmarker([])) or created[-1])
    finder, photo = quality.FaceFinder(), Image.new("RGB", (50, 50))
    finder.close()
    finder.find(photo)
    finder.find(photo)
    assert len(created) == 1
    finder.close()
    finder.close()
    assert created[0].closed
    assert finder.find(photo).count == 0 and len(created) == 2


# --- cache and pipeline ----------------------------------------------------


def test_cache_round_trips_analysis_and_ignores_other_model_versions(tmp_path):
    file = ImageFile(Path("x.jpg"), 10, 20)
    found = analysis(faces=2, eyes_closed=0.25, taken_at=1234.5)
    with HashCache(tmp_path / "cache.db") as cache:
        cache.put_analysis(file, "v1", found)
        assert cache.get_analysis(file, "v1") == found
        assert cache.get_analysis(file, "v2") is None
        assert cache.get_analysis(ImageFile(Path("x.jpg"), 11, 20), "v1") is None


@pytest.fixture
def fake_models(monkeypatch):
    """Analyse without model files: embeddings come from the picture's mean colour."""
    calls = []

    def embed(self, pictures):
        calls.append(len(pictures))
        rows = [np.resize(np.asarray(picture, dtype=np.float32).mean(axis=(0, 1)), 512) + 1 for picture in pictures]
        return np.stack(rows) / np.linalg.norm(np.stack(rows), axis=1, keepdims=True)

    monkeypatch.setattr(models, "missing", lambda: [])
    monkeypatch.setattr(analyzer.Embedder, "embed", embed)
    monkeypatch.setattr(analyzer, "faces_installed", lambda: False)
    return calls


def test_scan_with_analysis_attaches_results_and_caches_them(library, tmp_path, fake_models):
    with HashCache(tmp_path / "cache.db") as cache:
        first = pipeline.run_scan([library["root"]], cache, analyze=True)
    assert all(image.analysis for image in first.images)
    assert sum(fake_models) == len(first.images)
    assert first.scene_pairs  # every variant of the base picture has the same mean colour

    fake_models.clear()
    with HashCache(tmp_path / "cache.db") as cache:
        second = pipeline.run_scan([library["root"]], cache, analyze=True)
    assert fake_models == []
    assert sorted(second.images, key=str) == sorted(first.images, key=str)


def test_analysis_progress_and_cancel(library, fake_models):
    events = []
    pipeline.run_scan([library["root"]], progress=lambda *event: events.append(event), analyze=True)
    assert events[-1] == ("analyzing", 6, 6)

    hashed = []

    def cancel_once_analysing() -> bool:
        return bool(hashed)

    with pytest.raises(pipeline.ScanCancelled):
        pipeline.run_scan(
            [library["root"]],
            progress=lambda phase, *_: phase == "analyzing" and hashed.append(1),
            cancel=cancel_once_analysing,
            analyze=True,
        )


def hashed(path: Path) -> HashedImage:
    stat = path.stat()
    return HashedImage(ImageFile(path, stat.st_size, stat.st_mtime_ns), None, 0, 640, 480)


def test_unreadable_photos_are_left_out_but_still_counted(library, fake_models):
    events = []
    found = analyzer.analyze_images([hashed(library["broken"]), hashed(library["base"])], lambda *event: events.append(event))
    assert set(found) == {library["base"]} and events == [(2, 2)]


def test_a_batch_of_only_unreadable_photos_needs_no_model(library):
    assert analyzer.analyze_images([hashed(library["broken"])]) == {}


def test_capture_time_uses_exif_and_falls_back_to_the_file_time(library, fake_models):
    exif = Image.Exif()
    exif[0x0132] = "2001:02:03 04:05:06"
    dated = library["root"] / "dated.jpg"
    make_picture(1).save(dated, exif=exif)
    found = analyzer.analyze_images([hashed(dated), hashed(library["base"])])
    assert found[library["base"]].taken_at == pytest.approx(library["base"].stat().st_mtime)
    assert found[dated].taken_at < found[library["base"]].taken_at - 10 * 365 * 24 * 3600


def test_photos_are_loaded_ahead_but_only_by_a_few_batches(monkeypatch):
    next_batch_started, too_far_ahead = threading.Event(), threading.Event()

    def decode(image):
        if image == analyzer._BATCH:
            next_batch_started.set()
        if image >= 4 * analyzer._BATCH:
            too_far_ahead.set()
        return None, float(image)

    monkeypatch.setattr(analyzer, "_decode", decode)
    count = 10 * analyzer._BATCH + 1
    batches = analyzer._batches(range(count))
    first = next(batches)
    assert next_batch_started.wait(5)  # the next photos load while this batch is analysed
    assert not too_far_ahead.wait(0.5)  # but a slow model must not fill the memory with photos
    rest = [item for batch in batches for item in batch]
    assert [(image, taken_at) for image, _picture, taken_at in [*first, *rest]] == [(n, float(n)) for n in range(count)]


def test_faces_are_recorded_and_the_finder_is_closed_even_after_an_error(library, fake_models, monkeypatch):
    finders = []

    class Finder:
        def __init__(self):
            self.closed = False
            finders.append(self)

        def find(self, _picture):
            return quality.Faces(2, 0.75, [(0, 0, 50, 50)])

        def close(self):
            self.closed = True

    monkeypatch.setattr(analyzer, "faces_installed", lambda: True)
    monkeypatch.setattr(analyzer, "FaceFinder", Finder)
    found = analyzer.analyze_images([hashed(library["base"])])[library["base"]]
    assert (found.faces, found.eyes_closed) == (2, 0.75)

    def fail(_self, _pictures):
        raise RuntimeError("inference failed")

    monkeypatch.setattr(analyzer.Embedder, "embed", fail)
    with pytest.raises(RuntimeError, match="inference failed"):
        analyzer.analyze_images([hashed(library["base"])])
    assert [finder.closed for finder in finders] == [True, True]


def test_cancelled_analysis_is_saved_and_continues_where_it_stopped(library, tmp_path, fake_models, monkeypatch):
    monkeypatch.setattr(analyzer, "_BATCH", 2)
    analysed = []

    def progress(phase, done, _total):
        if phase == "analyzing" and done:
            analysed.append(done)

    with HashCache(tmp_path / "cache.db") as cache:
        with pytest.raises(pipeline.ScanCancelled):
            pipeline.run_scan([library["root"]], cache, progress, lambda: bool(analysed), analyze=True)
        other_program = sqlite3.connect(tmp_path / "cache.db")
        assert other_program.execute("SELECT COUNT(*) FROM analysis").fetchone() == (2,)
        other_program.close()

    fake_models.clear()
    with HashCache(tmp_path / "cache.db") as cache:
        result = pipeline.run_scan([library["root"]], cache, analyze=True)
    assert sum(fake_models) == 4 and all(image.analysis for image in result.images)


def test_missing_models_are_downloaded_before_the_analysis(library, fake_models, monkeypatch):
    events = []

    def download(missing, progress, cancel):
        assert missing == [models.CLIP] and not cancel()
        progress(5, 10)

    monkeypatch.setattr(models, "missing", lambda: [models.CLIP])
    monkeypatch.setattr(models, "download", download)
    pipeline.run_scan([library["root"]], progress=lambda *event: events.append(event), analyze=True)
    phases = [phase for phase, _done, _total in events]
    assert ("downloading", 5, 10) in events and phases.index("downloading") < phases.index("analyzing")


def test_scan_can_be_cancelled_during_the_model_download(library, fake_models, monkeypatch):
    downloading = []

    def download(_missing, progress, cancel):
        progress(5, 10)
        cancel()
        pytest.fail("the download went on after the scan was cancelled")

    monkeypatch.setattr(models, "missing", lambda: [models.CLIP])
    monkeypatch.setattr(models, "download", download)
    with pytest.raises(pipeline.ScanCancelled):
        pipeline.run_scan(
            [library["root"]],
            progress=lambda phase, *_: phase == "downloading" and downloading.append(1),
            cancel=lambda: bool(downloading),
            analyze=True,
        )
    assert fake_models == []


needs_models = pytest.mark.skipif(models.missing() != [], reason="AI models not downloaded")


@needs_models
def test_real_model_scores_do_not_depend_on_order_or_batch(real_models):
    pictures = [make_picture(seed) for seed in range(1, 7)]
    embedder = embedding.Embedder()
    together = embedder.embed(pictures)
    np.testing.assert_array_equal(embedder.embed(pictures[::-1])[::-1], together)
    np.testing.assert_array_equal(np.vstack([embedder.embed([picture]) for picture in pictures]), together)


@needs_models
def test_real_models_score_a_blurred_copy_lower(library, real_models):
    blurred = library["root"] / "blurred.png"
    Image.open(library["base"]).filter(ImageFilter.GaussianBlur(5)).save(blurred)
    images = pipeline.run_scan([library["root"]], analyze=True).images
    by_name = {image.file.path.name: image for image in images}
    base, soft = by_name["base.png"].analysis, by_name["blurred.png"].analysis
    assert soft.sharpness < base.sharpness / 4
    assert names(rank([by_name["blurred.png"], by_name["base.png"]]))[0] == "base.png"
