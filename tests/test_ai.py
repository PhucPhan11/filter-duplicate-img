from pathlib import Path

import pytest
from PIL import Image, ImageFilter

from dupimg.core.ai.analysis import Analysis, reasons, scores
from dupimg.core.cache import HashCache
from dupimg.core.grouping import build_groups
from dupimg.core.hashing import HashedImage
from dupimg.core.keeper import rank, suggested_removals
from dupimg.core.scanner import ImageFile

from conftest import make_picture

np = pytest.importorskip("numpy")
pytest.importorskip("onnxruntime")

from dupimg.core.ai import analyzer, models, quality, scenes  # noqa: E402
from dupimg.core import pipeline  # noqa: E402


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


def test_aesthetic_head_ships_with_the_package():
    assert quality.aesthetic(np.stack([vector(1), vector(2)])).shape == (2,)


# --- scoring and the keeper ------------------------------------------------


def test_scores_penalise_blur_closed_eyes_and_clipping():
    good = analysis()
    for flawed in (analysis(sharpness=20), analysis(faces=1, eyes_closed=0.9), analysis(highlights=0.4)):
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
    assert groups[0].suggested == {b.file.path} or groups[0].suggested == {a.file.path}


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


@pytest.mark.skipif(models.missing() != [], reason="AI models not downloaded")
def test_real_models_score_a_blurred_copy_lower(library):
    blurred = library["root"] / "blurred.png"
    Image.open(library["base"]).filter(ImageFilter.GaussianBlur(5)).save(blurred)
    images = pipeline.run_scan([library["root"]], analyze=True).images
    by_name = {image.file.path.name: image for image in images}
    base, soft = by_name["base.png"].analysis, by_name["blurred.png"].analysis
    assert soft.sharpness < base.sharpness / 4
    assert names(rank([by_name["blurred.png"], by_name["base.png"]]))[0] == "base.png"
