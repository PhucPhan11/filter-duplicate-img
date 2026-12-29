import json
import os
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageCms

from conftest import make_picture
from dupimg.core.imaging import decode
from dupimg.core.watermark import presets as logo_presets
from dupimg.core.watermark import render
from dupimg.core.watermark import settings as wm_settings
from dupimg.core.imaging.decode import UnsupportedForExport, load_full
from dupimg.core.imaging.scanner import ImageFile
from dupimg.core.watermark import export
from dupimg.core.watermark.export import ExportResult, collect_images, export_watermarked
from dupimg.core.watermark.naming import render_name, template_problem
from dupimg.core.watermark.presets import LogoPreset, presets, remove_preset, save_preset
from dupimg.core.watermark.render import apply_watermark, load_logo
from dupimg.core.watermark.settings import ANCHORS, WatermarkSettings

RED = (255, 0, 0, 255)


def scanned(path: Path) -> ImageFile:
    stat = path.stat()
    return ImageFile(path, stat.st_size, stat.st_mtime_ns)


def solid_logo(size=(40, 20)) -> Image.Image:
    return Image.new("RGBA", size, RED)


def red_box(image: Image.Image) -> tuple[int, int, int, int] | None:
    """Bounding box of the clearly red pixels."""
    mask = image.convert("RGB").point(lambda v: 255 if v > 200 else 0).getchannel("R")
    other = image.convert("RGB").getchannel("G").point(lambda v: 255 if v < 60 else 0)
    return ImageChops.multiply(mask, other).getbbox()


# --- drawing ---------------------------------------------------------------


@pytest.mark.parametrize("anchor", ANCHORS)
def test_the_logo_lands_at_the_anchor(anchor):
    photo = Image.new("RGB", (1000, 500), "black")
    settings = WatermarkSettings(use_logo=True, logo_anchor=anchor, logo_scale=0.2, logo_margin=0.04, logo_opacity=1.0)
    box = red_box(apply_watermark(photo, settings, solid_logo()))
    # Logo's longer side is 20% of the shorter side (500) = 100 x 50; margin 4% of 500 = 20.
    assert (box[2] - box[0], box[3] - box[1]) == (100, 50)
    vertical, horizontal = anchor.split("-")
    expected_x = {"left": 20, "center": 450, "right": 880}[horizontal]
    expected_y = {"top": 20, "middle": 225, "bottom": 430}[vertical]
    assert (box[0], box[1]) == (expected_x, expected_y)


def test_opacity_blends_the_mark_with_the_photo():
    photo = Image.new("RGB", (200, 200), "black")
    settings = WatermarkSettings(use_logo=True, logo_anchor="middle-center", logo_opacity=0.5)
    assert apply_watermark(photo, settings, solid_logo()).getpixel((100, 100)) == (128, 0, 0)


def both(**fields) -> WatermarkSettings:
    """Logo and green text, both fully opaque."""
    values = {"use_logo": True, "text": "© Test", "text_color": "#00ff00", "logo_opacity": 1.0, "text_opacity": 1.0}
    return WatermarkSettings(**values | fields)


def green_box(image: Image.Image) -> tuple[int, int, int, int] | None:
    return image.convert("RGB").getchannel("G").point(lambda v: 255 if v > 200 else 0).getbbox()


def test_marks_that_share_an_anchor_stack_logo_above_text():
    photo = Image.new("RGB", (800, 600), "black")
    out = apply_watermark(photo, both(logo_anchor="top-left", text_anchor="top-left"), solid_logo())
    green, logo = green_box(out), red_box(out)
    assert green is not None and logo is not None
    assert green[1] > logo[3]  # text below the logo
    assert green[0] == logo[0]  # both aligned left


def test_logo_and_text_each_go_to_their_own_corner():
    photo = Image.new("RGB", (800, 600), "black")
    settings = both(logo_anchor="top-left", text_anchor="bottom-right", logo_margin=0.05, text_margin=0.0)
    out = apply_watermark(photo, settings, solid_logo())
    logo, green = red_box(out), green_box(out)
    assert logo[:2] == (30, 30)  # 5% of 600
    assert green[2] >= 795 and green[3] >= 595  # flush with the bottom-right corner
    assert green[0] > 400 and green[1] > 300


def test_logo_and_text_each_have_their_own_opacity():
    photo = Image.new("RGB", (800, 600), "black")
    settings = both(logo_anchor="top-left", text_anchor="bottom-left", logo_opacity=0.5, text_opacity=1.0)
    out = apply_watermark(photo, settings, Image.new("RGBA", (40, 20), (255, 255, 255, 255)))
    assert out.getpixel((15, 15)) == (128, 128, 128)  # half-strength white logo
    assert out.getchannel("G").crop((0, 300, 800, 600)).getextrema()[1] == 255  # full-strength text


def test_unticked_marks_are_not_drawn():
    photo = Image.new("RGB", (400, 300), "black")
    no_logo = both(use_logo=False, logo_path="logo.png", text_anchor="bottom-right")
    out = apply_watermark(photo, no_logo, solid_logo())
    assert red_box(out) is None and green_box(out) is not None
    no_text = both(use_text=False)
    out = apply_watermark(photo, no_text, solid_logo())
    assert red_box(out) is not None and green_box(out) is None


def test_text_wider_than_the_photo_is_cut_off_not_an_error():
    photo = Image.new("RGB", (60, 40), "black")
    settings = WatermarkSettings(text="a very long watermark text", text_size=0.5, text_anchor="middle-center")
    assert apply_watermark(photo, settings).size == (60, 40)


@pytest.mark.parametrize(
    ("settings", "problem"),
    [
        (WatermarkSettings(use_text=False), "Tick Logo watermark or Text watermark."),
        (WatermarkSettings(use_logo=True, use_text=False), "Choose a logo file."),
        (WatermarkSettings(text="  "), "Type the watermark text."),
        (WatermarkSettings(use_logo=True, logo_path="l.png", use_text=False), ""),
        (WatermarkSettings(text="hi"), ""),
    ],
)
def test_settings_problems(settings, problem):
    assert wm_settings.settings_problem(settings) == problem


def test_export_with_nothing_to_draw_stops_before_it_starts(library, tmp_path):
    with pytest.raises(ValueError, match="Tick Logo watermark"):
        export_watermarked([scanned(library["base"])], tmp_path / "out", WatermarkSettings(use_text=False))
    assert not (tmp_path / "out").exists()


def test_text_is_drawn_under_the_logo_by_default():
    photo = Image.new("RGB", (800, 600), "black")
    out = apply_watermark(photo, both(), solid_logo())
    green, logo = green_box(out), red_box(out)
    assert green[1] > logo[3]  # text below the logo
    assert abs(green[2] - logo[2]) <= 2  # both aligned right (text edges are anti-aliased)


@pytest.mark.parametrize("mode", ["RGB", "RGBA", "L", "LA", "CMYK", "P"])
@pytest.mark.parametrize(
    ("logo_anchor", "text_anchor", "logo_margin"),
    [
        ("bottom-right", "bottom-right", 0.02),
        ("top-left", "middle-center", 0.0),
        ("bottom-left", "top-right", -0.1),  # partly off the photo
        ("top-left", "bottom-right", -0.5),  # the logo is wholly off the photo
    ],
)
def test_blending_only_under_the_marks_matches_blending_the_whole_photo(
    monkeypatch, mode, logo_anchor, text_anchor, logo_margin
):
    photo = make_picture(9, (300, 200)).convert(mode)
    logo = make_picture(10, (80, 50)).convert("RGBA")
    logo.putalpha(Image.linear_gradient("L").resize(logo.size))
    settings = both(
        logo_anchor=logo_anchor, text_anchor=text_anchor, logo_margin=logo_margin, logo_scale=0.4, logo_opacity=0.7
    )
    fast = apply_watermark(photo, settings, logo)
    monkeypatch.setattr(render, "_REGION_MODES", frozenset())  # force the whole-photo blend
    whole = apply_watermark(photo, settings, logo)
    assert (fast.mode, fast.size) == (whole.mode, whole.size)
    assert fast.tobytes() == whole.tobytes()
    assert photo.tobytes() == make_picture(9, (300, 200)).convert(mode).tobytes()  # the source is untouched


def test_the_watermarker_resizes_the_logo_once_per_photo_size(monkeypatch):
    logo = solid_logo((400, 200))
    calls = []
    real_resize = Image.Image.resize

    def counting_resize(self, *args, **kwargs):
        if self.size == logo.size and self.mode == "RGBA":  # Pillow resizes a premultiplied "RGBa" copy inside
            calls.append(args[0])
        return real_resize(self, *args, **kwargs)

    monkeypatch.setattr(Image.Image, "resize", counting_resize)
    marker = render.Watermarker(WatermarkSettings(use_logo=True, logo_path="l.png", use_text=False), logo)
    for _ in range(5):
        assert red_box(marker.apply(Image.new("RGB", (1000, 500), "black"))) is not None
    assert len(calls) == 1
    marker.apply(Image.new("RGB", (500, 1000), "black"))
    marker.apply(Image.new("RGB", (600, 600), "black"))
    assert len(calls) == 2  # the same shorter side needs the same logo size


def test_nothing_to_draw_leaves_the_photo_as_it_was():
    photo = make_picture(3, (120, 80))
    assert apply_watermark(photo, WatermarkSettings()).tobytes() == photo.tobytes()


@pytest.mark.parametrize("mode", ["RGB", "RGBA", "L", "CMYK", "P"])
def test_the_photo_keeps_its_mode_where_it_can(mode):
    photo = Image.new(mode, (100, 100))
    out = apply_watermark(photo, WatermarkSettings(text="x"))
    assert out.mode == ("RGB" if mode == "P" else mode)
    assert out.size == photo.size


# --- loading at full size ----------------------------------------------------


def test_load_full_is_upright_full_size_with_orientation_reset(library):
    full = load_full(library["rotated"])
    assert full.image.size == (640, 480)
    assert full.format == "JPEG"
    exif = Image.Exif()
    exif.load(full.exif)
    assert 0x0112 not in exif


def test_load_full_refuses_animations(tmp_path):
    path = tmp_path / "anim.gif"
    frames = [make_picture(seed, (60, 40)) for seed in (1, 2)]
    frames[0].save(path, save_all=True, append_images=frames[1:])
    with pytest.raises(UnsupportedForExport):
        load_full(path)


def make_camera_mpo(path, size=(600, 400)):
    """A multi-picture JPEG as many cameras write it: the photo plus a small preview frame."""
    exif = Image.Exif()
    exif[0x0110] = "Camera"  # Model
    make_picture(7, size).save(
        path, "MPO", save_all=True, append_images=[make_picture(8, (160, 120))], exif=exif.tobytes()
    )
    with Image.open(path) as img:
        assert (img.format, img.n_frames) == ("MPO", 2)


def test_load_full_reads_the_main_image_of_a_multi_picture_jpeg(tmp_path):
    path = tmp_path / "DSC0001.JPG"
    make_camera_mpo(path)
    full = load_full(path)
    assert (full.format, full.image.size) == ("JPEG", (600, 400))
    exif = Image.Exif()
    exif.load(full.exif)
    assert exif[0x0110] == "Camera"


def test_export_writes_multi_picture_jpegs_as_jpeg(tmp_path):
    source = tmp_path / "DSC0001.JPG"
    make_camera_mpo(source)
    result = export_watermarked([scanned(source)], tmp_path / "out", WatermarkSettings(text="x"))
    assert result.failed == []
    with Image.open(result.written[0][1]) as img:
        assert (img.format, img.size) == ("JPEG", (600, 400))


def test_load_full_develops_raw_files_as_jpeg(tmp_path, monkeypatch):
    developed = make_picture(4, (300, 200))

    class FakeRaw:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def postprocess(self, **_kwargs):
            return developed

    monkeypatch.setattr(decode.rawpy, "imread", lambda _path: FakeRaw())
    monkeypatch.setattr(decode.Image, "fromarray", lambda array: array)  # numpy is only in the AI extra
    full = load_full(tmp_path / "shot.CR2")
    assert (full.format, full.image.size) == ("JPEG", (300, 200))


# --- export ------------------------------------------------------------------


def test_export_keeps_size_format_exif_and_leaves_the_original(library, tmp_path):
    out_dir = tmp_path / "out"
    sources = [library["rotated"], library["base"]]
    before = {path: path.read_bytes() for path in sources}
    result = export_watermarked([scanned(p) for p in sources], out_dir, WatermarkSettings(text="hello"))

    assert result.failed == []
    assert [(src, dst.name) for src, dst in result.written] == [
        (library["rotated"], "rotated.jpg"),
        (library["base"], "base.png"),
    ]
    with Image.open(out_dir / "rotated.jpg") as img:
        assert (img.format, img.size) == ("JPEG", (640, 480))  # stored upright now
        assert img.getexif().get(0x0112, 1) == 1
    with Image.open(out_dir / "base.png") as img:
        assert (img.format, img.size) == ("PNG", (640, 480))
    assert {path: path.read_bytes() for path in sources} == before


def test_export_never_overwrites(library, tmp_path):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    (out_dir / "base.png").write_bytes(b"mine")
    image = scanned(library["base"])
    result = export_watermarked([image, image], out_dir, WatermarkSettings(text="x"))
    assert [dst.name for _src, dst in result.written] == ["base (2).png", "base (3).png"]
    assert (out_dir / "base.png").read_bytes() == b"mine"


def test_export_keeps_the_colour_profile(tmp_path):
    source = tmp_path / "srgb.jpg"
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    make_picture(5).save(source, icc_profile=icc)
    result = export_watermarked([scanned(source)], tmp_path / "out", WatermarkSettings(text="x"))
    with Image.open(result.written[0][1]) as img:
        assert img.info.get("icc_profile") == icc


def test_changed_and_broken_files_fail_without_stopping_the_rest(library, tmp_path):
    changed = scanned(library["other"])
    os.utime(library["other"], ns=(0, changed.mtime_ns + 10**9))
    images = [changed, scanned(library["broken"]), scanned(library["base"])]
    result = export_watermarked(images, tmp_path / "out", WatermarkSettings(text="x"))

    assert [src for src, _dst in result.written] == [library["base"]]
    reasons = dict(result.failed)
    assert reasons[library["other"]] == "file changed since the scan"
    assert library["broken"] in reasons
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["base.png"]  # no half-written file


def test_a_failed_save_leaves_no_partial_file(library, tmp_path, monkeypatch):
    def broken_save(self, *_args, **_kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(Image.Image, "save", broken_save)
    result = export_watermarked([scanned(library["base"])], tmp_path / "out", WatermarkSettings(text="x"))
    assert result.failed == [(library["base"], "OSError: disk full")]
    assert list((tmp_path / "out").iterdir()) == []


def test_export_reports_progress_and_can_be_cancelled(library, tmp_path):
    images = [scanned(library["base"]), scanned(library["other"]), scanned(library["resized"])]
    seen = []
    result = export_watermarked(
        images, tmp_path / "out", WatermarkSettings(text="x"), lambda d, t: seen.append((d, t)), lambda: len(seen) >= 2
    )
    assert result.cancelled
    assert seen == [(0, 3), (1, 3)]
    assert len(result.written) == 2

    seen.clear()
    export_watermarked(images, tmp_path / "out2", WatermarkSettings(text="x"), lambda d, t: seen.append((d, t)))
    assert seen[-1] == (3, 3)


def pool_batch(library, tmp_path):
    """Files covering every outcome: same names, a changed file, an unreadable file, a logo."""
    changed = scanned(library["other"])
    os.utime(library["other"], ns=(0, changed.mtime_ns + 10**9))
    logo_path = tmp_path / "logo.png"
    solid_logo((60, 30)).save(logo_path)
    files = [scanned(library[k]) for k in ("base", "jpeg", "rotated")] + [changed, scanned(library["broken"])]
    files += [scanned(library["copy"]), scanned(library["base"])]
    settings = both(logo_path=str(logo_path), name_template="{name}_{n}", sequence_start=8)
    return files, settings


def exported(result: ExportResult, out_dir: Path):
    return (
        [(src, dst.name) for src, dst in result.written],
        result.failed,
        result.cancelled,
        {p.name: p.read_bytes() for p in out_dir.iterdir()},
    )


def test_the_process_pool_gives_the_same_results_as_exporting_in_process(library, tmp_path, monkeypatch):
    files, settings = pool_batch(library, tmp_path)
    inline_seen, pool_seen = [], []
    inline = export_watermarked(files, tmp_path / "inline", settings, lambda d, t: inline_seen.append((d, t)))
    monkeypatch.setattr(export, "_INLINE_LIMIT", 0)
    monkeypatch.setattr(export, "_WORKERS", 2)
    pooled = export_watermarked(files, tmp_path / "pool", settings, lambda d, t: pool_seen.append((d, t)))

    assert exported(pooled, tmp_path / "pool") == exported(inline, tmp_path / "inline")
    assert pool_seen == inline_seen == [(i, 7) for i in range(8)]
    names = [dst.name for _src, dst in pooled.written]
    assert names == ["base_008.png", "recompressed_009.jpg", "rotated_010.jpg", "copy_013.png", "base_014.png"]
    reasons = dict(pooled.failed)
    assert reasons[library["other"]] == "file changed since the scan"
    assert library["broken"] in reasons
    with Image.open(tmp_path / "pool" / "rotated_010.jpg") as img:
        assert red_box(img) is not None and img.getexif().get(0x0112, 1) == 1


def test_cancelling_the_process_pool_stops_and_leaves_no_partial_file(library, tmp_path, monkeypatch):
    files, settings = pool_batch(library, tmp_path)
    monkeypatch.setattr(export, "_INLINE_LIMIT", 0)
    monkeypatch.setattr(export, "_WORKERS", 2)
    seen = []
    result = export_watermarked(
        files, tmp_path / "out", settings, lambda d, t: seen.append((d, t)), lambda: len(seen) >= 2
    )
    assert result.cancelled
    assert seen == [(0, 7), (1, 7)]
    assert [dst.name for _src, dst in result.written] == ["base_008.png", "recompressed_009.jpg"]
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["base_008.png", "recompressed_009.jpg"]


def test_the_process_pool_reports_a_logo_it_cannot_read_before_writing(library, tmp_path, monkeypatch):
    monkeypatch.setattr(export, "_INLINE_LIMIT", 0)
    settings = WatermarkSettings(use_logo=True, logo_path=str(tmp_path / "missing.png"), use_text=False)
    with pytest.raises(OSError):
        export_watermarked([scanned(library["base"])], tmp_path / "out", settings)
    assert list((tmp_path / "out").iterdir()) == []


def test_export_uses_the_logo_file(library, tmp_path):
    logo_path = tmp_path / "logo.png"
    solid_logo().save(logo_path)
    settings = WatermarkSettings(
        use_logo=True, use_text=False, logo_path=str(logo_path), logo_opacity=1.0, logo_anchor="top-left"
    )
    result = export_watermarked([scanned(library["base"])], tmp_path / "out", settings)
    with Image.open(result.written[0][1]) as img:
        assert img.getpixel((15, 15))[:3] == (255, 0, 0)


def test_an_unreadable_logo_stops_the_export_before_it_starts(library, tmp_path):
    settings = WatermarkSettings(use_logo=True, use_text=False, logo_path=str(tmp_path / "missing.png"))
    with pytest.raises(OSError):
        export_watermarked([scanned(library["base"])], tmp_path / "out", settings)


# --- logo presets ----------------------------------------------------------

LOGO_HT = LogoPreset("Logo HT", "builtin:Logo HT.png", True)


def logo_at(path: Path, colour=RED) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", (40, 20), colour).save(path)
    return path


def test_the_built_in_logos_can_be_picked_and_read():
    assert LOGO_HT in presets()
    for preset in presets():  # nothing has been saved, so these all come with the app
        logo = load_logo(preset.logo_path)
        assert preset.built_in and logo.mode == "RGBA"
        assert logo.getchannel("A").getextrema() == (0, 255)  # a cut-out, not a filled rectangle


@pytest.mark.parametrize("limit", [4, 0], ids=["inline", "process pool"])
def test_export_stamps_a_built_in_logo(library, tmp_path, monkeypatch, limit):
    monkeypatch.setattr(export, "_INLINE_LIMIT", limit)
    settings = WatermarkSettings(
        use_logo=True, use_text=False, logo_path=LOGO_HT.logo_path, logo_scale=0.5, logo_opacity=1.0,
        logo_anchor="top-left", logo_margin=0.0,
    )  # fmt: skip
    result = export_watermarked([scanned(library["base"])], tmp_path / "out", settings)
    assert result.failed == []
    with Image.open(result.written[0][1]) as img:  # 640 x 480, so the logo covers 240 x 240
        r, g, b = img.getpixel((120, 30))[:3]  # the pale blue sky above the cross
    assert abs(r - 193) < 6 and abs(g - 221) < 6 and abs(b - 235) < 6


def test_a_saved_preset_outlives_the_original_file(tmp_path):
    original = logo_at(tmp_path / "Downloads" / "Youth.v2.png")
    content = original.read_bytes()
    saved = save_preset(original)
    original.unlink()
    assert (saved.name, saved.built_in) == ("Youth.v2", False)
    assert presets()[-1] == saved and presets()[0].built_in
    assert Path(saved.logo_path).read_bytes() == content
    assert load_logo(saved.logo_path).size == (40, 20)


def test_a_logo_that_is_already_a_preset_is_not_saved_twice(tmp_path):
    original = logo_at(tmp_path / "logo.png")
    saved = save_preset(original)
    assert save_preset(original) == save_preset(saved.logo_path) == saved
    copy = tmp_path / "church.png"
    copy.write_bytes((logo_presets.BUILT_IN_DIR / "Logo HT.png").read_bytes())
    assert save_preset(copy) == LOGO_HT
    assert [preset for preset in presets() if not preset.built_in] == [saved]


def test_presets_never_share_a_name_or_replace_each_other(tmp_path):
    first = save_preset(logo_at(tmp_path / "a" / "logo.png", "red"))
    before = Path(first.logo_path).read_bytes()
    second = save_preset(logo_at(tmp_path / "b" / "LOGO.png", "blue"))
    third = save_preset(logo_at(tmp_path / "c" / "logo.webp", "green"))
    like_built_in = save_preset(logo_at(tmp_path / "d" / "Logo HT.png", "white"))
    assert [first.name, second.name, third.name] == ["logo", "LOGO (2)", "logo (3)"]
    assert like_built_in.name == "Logo HT (2)"
    assert Path(first.logo_path).read_bytes() == before


def test_other_files_in_the_presets_folder_are_ignored(tmp_path):
    saved = save_preset(logo_at(tmp_path / "logo.png"))
    folder = logo_presets.presets_dir()
    (folder / "notes.txt").write_text("not a logo")
    (folder / "folder.png").mkdir()
    assert [preset for preset in presets() if not preset.built_in] == [saved]


def test_a_failed_save_leaves_no_partial_preset(tmp_path, monkeypatch):
    original = logo_at(tmp_path / "logo.png")
    real_open = Path.open

    class FullDisk:
        def __init__(self, handle):
            self._handle = handle

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            self._handle.close()

        def write(self, data):
            self._handle.write(data[:5])
            raise OSError("disk full")

    def open_(self, mode="r", *args, **kwargs):
        handle = real_open(self, mode, *args, **kwargs)
        return FullDisk(handle) if mode == "xb" else handle

    monkeypatch.setattr(Path, "open", open_)
    with pytest.raises(OSError, match="disk full"):
        save_preset(original)
    assert list(logo_presets.presets_dir().iterdir()) == []


def test_removing_a_preset_sends_only_the_apps_copy_to_the_recycle_bin(tmp_path, monkeypatch):
    sent = []
    monkeypatch.setattr(logo_presets, "send2trash", sent.append)
    saved = save_preset(logo_at(tmp_path / "logo.png"))
    remove_preset(saved)
    assert sent == [saved.logo_path] and Path(sent[0]).parent == logo_presets.presets_dir()
    with pytest.raises(ValueError, match="comes with the app"):
        remove_preset(LOGO_HT)
    assert len(sent) == 1


# --- choosing the images ---------------------------------------------------


def test_collect_images_searches_folders_keeps_order_and_skips_the_rest(library, tmp_path):
    paths = [
        library["other"],
        library["root"] / "sub",  # copy.png and rotated.jpg
        library["text"],
        tmp_path / "missing.jpg",
        library["copy"],  # already found in sub
    ]
    found, skipped = collect_images(paths)
    assert [file.path.name for file in found] == ["other.png", *sorted(p.name for p in (library["root"] / "sub").iterdir())]
    assert found[0] == scanned(library["other"])
    assert [(path.name, reason) for path, reason in skipped][0] == ("notes.txt", "not an image file")
    assert skipped[1][0] == tmp_path / "missing.jpg"


def test_collect_images_includes_every_image_under_a_folder(library):
    found, skipped = collect_images([str(library["root"])])
    assert {file.path.name for file in found} == {
        "base.png", "copy.png", "resized.png", "recompressed.jpg", "rotated.jpg", "other.png", "broken.jpg"
    }  # fmt: skip
    assert skipped == []


# --- remembered settings -----------------------------------------------------


def test_settings_round_trip():
    chosen = WatermarkSettings(
        use_logo=True, logo_path="C:/logo.png", logo_opacity=0.5, logo_anchor="top-left",
        use_text=False, text="© me", text_opacity=0.9, text_anchor="bottom-center", text_margin=0.05,
    )  # fmt: skip
    wm_settings.save_settings(chosen, Path("D:/export"))
    assert wm_settings.load_settings() == (chosen, Path("D:/export"))


def test_missing_or_corrupt_settings_fall_back_to_defaults():
    assert wm_settings.load_settings() == (WatermarkSettings(), None)
    path = wm_settings.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{not json")
    assert wm_settings.load_settings() == (WatermarkSettings(), None)
    path.write_text("[1, 2]")
    assert wm_settings.load_settings() == (WatermarkSettings(), None)


def test_invalid_settings_values_are_replaced_one_by_one():
    path = wm_settings.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "use_logo": "yes", "use_text": True, "text": 5, "logo_opacity": 1, "text_anchor": "nowhere",
        "jpeg_quality": True, "logo_path": 3, "output_dir": "",
    }  # fmt: skip
    path.write_text(json.dumps(data))
    settings, out_dir = wm_settings.load_settings()
    assert settings == WatermarkSettings(logo_opacity=1.0)
    assert out_dir is None


def test_settings_from_before_separate_marks_still_load():
    path = wm_settings.settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    old = {"logo_path": "C:/logo.png", "text": "© me", "opacity": 0.5, "anchor": "top-left", "margin": 0.04}
    path.write_text(json.dumps(old))
    settings, _out_dir = wm_settings.load_settings()
    assert (settings.use_logo, settings.use_text) == (True, True)
    assert (settings.logo_opacity, settings.text_opacity) == (0.5, 0.5)
    assert (settings.logo_anchor, settings.text_anchor) == ("top-left", "top-left")
    assert (settings.logo_margin, settings.text_margin) == (0.04, 0.04)

    path.write_text(json.dumps({"logo_path": "C:/logo.png", "text": ""}))  # a logo only
    assert wm_settings.load_settings()[0].use_text is False
    path.write_text(json.dumps({"logo_path": None, "text": ""}))  # nothing chosen yet
    settings = wm_settings.load_settings()[0]
    assert (settings.use_logo, settings.use_text) == (False, True)


def test_text_is_drawn_even_without_arial(monkeypatch):
    real_truetype = render.ImageFont.truetype

    def no_arial(font, *args, **kwargs):
        if font == "arial.ttf":
            raise OSError("cannot open resource")
        return real_truetype(font, *args, **kwargs)  # load_default uses this for its built-in font

    monkeypatch.setattr(render.ImageFont, "truetype", no_arial)
    render._font.cache_clear()
    try:
        out = apply_watermark(Image.new("RGB", (400, 300), "black"), WatermarkSettings(text="hi", text_opacity=1.0))
    finally:
        render._font.cache_clear()
    assert out.getbbox() is not None


# --- naming the copies -------------------------------------------------------

WHEN = datetime(2026, 11, 20, 14, 5, 9)


def test_every_name_token_is_filled_in():
    source = Path("C:/Trips/Da Lat/IMG_1234.jpg")
    template = "{folder}-{name}-{date}-{time}-{n}"
    assert render_name(template, source, 7, 10, WHEN) == "Da Lat-IMG_1234-2026-11-20-140509-007"


@pytest.mark.parametrize(("total", "expected"), [(1, "001"), (999, "001"), (1500, "0001"), (100000, "000001")])
def test_the_number_is_padded_to_fit_the_highest_number(total, expected):
    assert render_name("{n}", Path("a.jpg"), 1, total, WHEN) == expected


def test_characters_windows_forbids_are_replaced_and_an_empty_name_falls_back():
    assert render_name('a:b/c<d>?"*|e', Path("x.jpg"), 1, 1, WHEN) == "a_b_c_d_____e"
    assert render_name(" .. ", Path("x.jpg"), 1, 1, WHEN) == "x"


@pytest.mark.parametrize(
    ("template", "problem"),
    [("{name}", ""), ("Trip_{n}", ""), ("plain", ""), ("", "The file name can't be empty."),
     ("x_{nr}", "Unknown name part {nr}")],
)  # fmt: skip
def test_template_problems(template, problem):
    assert template_problem(template).startswith(problem) and (problem or template_problem(template) == "")


def test_an_invalid_template_stops_the_export_before_it_starts(library, tmp_path):
    with pytest.raises(ValueError, match="Unknown name part"):
        export_watermarked([scanned(library["base"])], tmp_path / "out", WatermarkSettings(text="x", name_template="{x}"))
    assert not (tmp_path / "out").exists()


def test_export_names_copies_in_list_order_with_their_own_extension(library, tmp_path):
    settings = WatermarkSettings(text="x", name_template="Trip_{n}", sequence_start=5)
    files = [scanned(library["base"]), scanned(library["broken"]), scanned(library["rotated"])]
    result = export_watermarked(files, tmp_path / "out", settings)
    # The broken file keeps its number (6), so numbers follow the list.
    assert [dst.name for _src, dst in result.written] == ["Trip_005.png", "Trip_007.jpg"]


def test_a_template_without_a_number_still_never_overwrites(library, tmp_path):
    settings = WatermarkSettings(text="x", name_template="same")
    result = export_watermarked([scanned(library["base"]), scanned(library["other"])], tmp_path / "out", settings)
    assert [dst.name for _src, dst in result.written] == ["same.png", "same (2).png"]


def test_date_comes_from_exif_or_else_the_modified_time(tmp_path):
    with_exif = tmp_path / "with.jpg"
    exif = Image.Exif()
    exif[0x0132] = "2024:01:02 03:04:05"
    make_picture(1).save(with_exif, exif=exif)
    without = tmp_path / "without.png"
    make_picture(2).save(without)
    os.utime(without, (datetime(2023, 5, 6, 7, 8, 9).timestamp(),) * 2)

    settings = WatermarkSettings(text="x", name_template="{date}_{time}")
    result = export_watermarked([scanned(with_exif), scanned(without)], tmp_path / "out", settings)
    assert [dst.name for _src, dst in result.written] == ["2024-01-02_030405.jpg", "2023-05-06_070809.png"]
    assert load_full(with_exif).taken_at == datetime(2024, 1, 2, 3, 4, 5).timestamp()


def test_naming_settings_are_remembered():
    chosen = WatermarkSettings(text="x", name_template="{date}_{n}", sequence_start=42)
    wm_settings.save_settings(chosen, None)
    assert wm_settings.load_settings() == (chosen, None)
