"""Checks that a built copy of the app works: dupimg --self-test REPORT [PHOTOS]

A build can start and still be broken: without its library, for one, HEIC support is
silently left out. So this scans, exports and opens the window for real, using worker
processes as the app does. It works in a temporary folder and leaves the user's cache,
settings and Recycle Bin alone.
"""

from __future__ import annotations

import os
import random
import shutil
import sys
import tempfile
import traceback
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from .core.ai import models
from .core.dedupe import pipeline
from .core.dedupe.cache import HashCache
from .core.dedupe.grouping import build_groups
from .core.watermark import export
from .core.watermark.presets import presets
from .core.watermark.render import load_logo
from .core.watermark.settings import WatermarkSettings

_SIZE = (320, 240)


def run(report: Path, photos: Path | None = None) -> int:
    """Run every check, write the results to `report`, and return the exit code: 0 if all passed.

    With `photos`, a folder of a few sample photos, those are scanned and exported as well.
    The results go to a file because the packaged app has no console.
    """
    checks: list[tuple[str, Callable[[Path], None]]] = [
        ("data files", _check_data_files),
        ("scan", _check_scan),
        ("watermark export", _check_export),
        ("main window", _check_window),
    ]
    if photos is not None:
        checks.append((f"photos in {photos}", lambda folder: _check_photos(photos, folder)))

    lines, failed = [], False
    before = os.environ.get("LOCALAPPDATA")
    with tempfile.TemporaryDirectory(prefix="dupimg-self-test-", ignore_cleanup_errors=True) as root:
        os.environ["LOCALAPPDATA"] = root
        try:
            for number, (name, check) in enumerate(checks):
                folder = Path(root) / str(number)
                folder.mkdir()
                try:
                    check(folder)
                except Exception:
                    failed = True
                    lines.append(f"FAILED  {name}\n{traceback.format_exc()}")
                else:
                    lines.append(f"ok      {name}")
        finally:
            if before is None:
                del os.environ["LOCALAPPDATA"]
            else:
                os.environ["LOCALAPPDATA"] = before
    lines.append("Self-test failed." if failed else "Self-test passed.")
    Path(report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return int(failed)


def _expect(ok: bool, problem: str) -> None:
    if not ok:
        raise RuntimeError(problem)


def _picture(seed: int) -> Image.Image:
    """A picture that no other seed looks like."""
    rng = random.Random(seed)
    image = Image.new("RGB", _SIZE, tuple(rng.randrange(256) for _ in range(3)))
    draw = ImageDraw.Draw(image)
    for _ in range(12):
        x, y = rng.randrange(_SIZE[0]), rng.randrange(_SIZE[1])
        box = (x, y, x + rng.randrange(30, 150), y + rng.randrange(30, 150))
        draw.rectangle(box, fill=tuple(rng.randrange(256) for _ in range(3)))
    return image


def _check_data_files(_folder: Path) -> None:
    _expect(models.AESTHETIC_WEIGHTS.is_file(), f"{models.AESTHETIC_WEIGHTS} is missing")
    logos = [preset for preset in presets() if preset.built_in]
    _expect(bool(logos), "no built-in logo was found")
    for logo in logos:
        load_logo(logo.logo_path)


def _check_scan(folder: Path) -> None:
    """Enough photos for worker processes, with one of them in three forms."""
    count = pipeline._INLINE_LIMIT + 1
    for seed in range(count):
        _picture(seed).save(folder / f"{seed}.jpg", quality=95)
    shutil.copy2(folder / "0.jpg", folder / "copy.jpg")
    _picture(0).save(folder / "other-format.heic", quality=90)
    cache = HashCache()
    try:
        result = pipeline.run_scan([folder], cache, workers=2)  # two show that workers start; more take longer
    finally:
        cache.close()
    _expect(not result.skipped, f"photos were skipped: {result.skipped}")
    _expect(len(result.images) == count + 2, f"{len(result.images)} of {count + 2} photos were scanned")
    groups = [sorted(image.file.path.name for image in group.images) for group in build_groups(result.images)]
    _expect(groups == [["0.jpg", "copy.jpg", "other-format.heic"]], f"unexpected groups: {groups}")


def _check_export(folder: Path) -> None:
    """Enough photos for worker processes, each stamped with a built-in logo in the bottom-right corner."""
    source, out = folder / "photos", folder / "out"
    source.mkdir()
    for seed in range(export._INLINE_LIMIT + 1):
        _picture(seed).save(source / f"{seed}.png")
    _picture(0).save(source / "photo.heic", quality=90)
    _export([source], out)
    for copy in out.glob("*.png"):
        with Image.open(copy) as marked, Image.open(source / copy.name) as original:
            changed = ImageChops.difference(marked.convert("RGB"), original.convert("RGB")).getbbox()
        in_corner = changed is not None and changed[0] > _SIZE[0] / 2 and changed[1] > _SIZE[1] / 2
        _expect(in_corner, f"the logo is not where it should be on {copy.name}: {changed}")


def _export(paths: list[Path], out: Path) -> None:
    logo = next(preset for preset in presets() if preset.built_in)
    files, skipped = export.collect_images(paths)
    settings = WatermarkSettings(use_logo=True, logo_path=logo.logo_path, use_text=False)
    result = export.export_watermarked(files, out, settings)
    _expect(not skipped and not result.failed, f"photos were not exported: {skipped + result.failed}")
    _expect(bool(files) and len(result.written) == len(files), f"{len(result.written)} of {len(files)} photos were exported")


def _check_window(_folder: Path) -> None:
    from PySide6.QtWidgets import QApplication

    from .ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    window = MainWindow()
    window.show()
    app.processEvents()
    visible = window.isVisible()
    window.close()
    _expect(visible, "the main window did not open")


def _check_photos(photos: Path, folder: Path) -> None:
    result = pipeline.run_scan([photos])
    _expect(bool(result.images) and not result.skipped, f"{len(result.images)} scanned, skipped: {result.skipped}")
    _export([photos], folder)
