"""Stamp a logo and/or text on photos and export them as new files. Originals are never changed."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .actions import _problem
from .hashing import load_full
from .scanner import IMAGE_EXTENSIONS, RAW_EXTENSIONS, ImageFile, Skipped, scan

ANCHORS = (
    "top-left", "top-center", "top-right",
    "middle-left", "middle-center", "middle-right",
    "bottom-left", "bottom-center", "bottom-right",
)  # fmt: skip

# Formats whose save() takes a quality setting.
_QUALITY_FORMATS = {"JPEG", "WEBP", "HEIF"}
# Modes kept as they are; anything else is saved as RGB, or RGBA if it has transparency.
_KEPT_MODES = {"RGB", "RGBA", "CMYK", "L", "LA"}


@dataclass(frozen=True, slots=True)
class WatermarkSettings:
    logo_path: str | None = None
    logo_scale: float = 0.15  # the logo's longer side, as a fraction of the photo's shorter side
    text: str = ""
    text_size: float = 0.035  # text height, as a fraction of the photo's shorter side
    text_color: str = "#ffffff"
    opacity: float = 0.8
    anchor: str = "bottom-right"
    margin: float = 0.02  # gap to the photo's edge, as a fraction of its shorter side
    jpeg_quality: int = 92
    name_template: str = "{name}"  # names of the copies; see NAME_TOKENS
    sequence_start: int = 1  # the number {n} gives the first file

    @property
    def is_empty(self) -> bool:
        return not self.logo_path and not self.text.strip()


@dataclass(slots=True)
class ExportResult:
    written: list[tuple[Path, Path]] = field(default_factory=list)  # (source, new file)
    failed: list[tuple[Path, str]] = field(default_factory=list)
    cancelled: bool = False


# --- drawing ---------------------------------------------------------------


@lru_cache(maxsize=16)
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def load_logo(path: str | Path) -> Image.Image:
    with Image.open(path) as logo:
        return logo.convert("RGBA")


def apply_watermark(image: Image.Image, settings: WatermarkSettings, logo: Image.Image | None = None) -> Image.Image:
    """Return a copy of `image` with the logo above the text, placed at the settings' anchor.

    Sizes are relative to the photo, so the mark looks the same on small and large photos.
    """
    width, height = image.size
    short = min(width, height)
    text = settings.text.strip()
    items: list[tuple[Image.Image | str, int, int]] = []
    if logo is not None:
        longest = max(1, round(settings.logo_scale * short))
        ratio = longest / max(logo.size)
        size = (max(1, round(logo.width * ratio)), max(1, round(logo.height * ratio)))
        items.append((logo.resize(size, Image.Resampling.LANCZOS), *size))
    if text:
        font = _font(max(6, round(settings.text_size * short)))
        left, top, right, bottom = font.getbbox(text)
        items.append((text, right - left, bottom - top))
    if not items:
        return image.copy()

    gap = round(0.01 * short)
    margin = round(settings.margin * short)
    block_w = max(w for _item, w, _h in items)
    block_h = sum(h for _item, _w, h in items) + gap * (len(items) - 1)
    vertical, horizontal = settings.anchor.split("-") if settings.anchor in ANCHORS else ("bottom", "right")
    x0 = _place(horizontal, width, block_w, margin, ("left", "center"))
    y = _place(vertical, height, block_h, margin, ("top", "middle"))

    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for item, w, h in items:
        x = _place(horizontal, block_w, w, 0, ("left", "center")) + x0
        if isinstance(item, Image.Image):
            overlay.alpha_composite(item, (x, y))
        else:
            left, top, _right, _bottom = font.getbbox(item)
            draw.text((x - left, y - top), item, font=font, fill=settings.text_color)
        y += h + gap
    alpha = max(0.0, min(1.0, settings.opacity))
    overlay.putalpha(overlay.getchannel("A").point(lambda a: round(a * alpha)))

    result = Image.alpha_composite(image.convert("RGBA"), overlay)
    if image.mode in _KEPT_MODES:
        return result if image.mode == "RGBA" else result.convert(image.mode)
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    return result if has_alpha else result.convert("RGB")


def _place(where: str, space: int, size: int, margin: int, before: tuple[str, str]) -> int:
    """Offset of something `size` long inside `space`: at the start, centred, or at the end."""
    if where == before[0]:
        return margin
    if where == before[1]:
        return (space - size) // 2
    return space - margin - size


# --- export ----------------------------------------------------------------


NAME_TOKENS = {
    "name": "original file name",
    "n": "sequence number (001, 002…)",
    "date": "date taken, YYYY-MM-DD",
    "time": "time taken, HHMMSS",
    "folder": "original folder name",
}
_TOKEN = re.compile(r"\{([^{}]*)\}")
_FORBIDDEN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def template_problem(template: str) -> str:
    """Why `template` cannot name files, or "" if it can."""
    if not template.strip():
        return "The file name can't be empty."
    for token in _TOKEN.findall(template):
        if token not in NAME_TOKENS:
            return f"Unknown name part {{{token}}}. Use {', '.join('{' + t + '}' for t in NAME_TOKENS)}."
    return ""


def render_name(template: str, source: Path, number: int, highest: int, when: datetime) -> str:
    """The new file name (without extension) for `source`, from a valid template.

    {n} is zero-padded to at least 3 digits, or as many as `highest` (the export's last number) has.
    Characters Windows does not allow become "_"; an empty result falls back to the original name.
    """
    values = {
        "name": source.stem,
        "n": str(number).zfill(max(3, len(str(highest)))),
        "date": when.strftime("%Y-%m-%d"),
        "time": when.strftime("%H%M%S"),
        "folder": source.parent.name,
    }
    name = _TOKEN.sub(lambda match: values.get(match.group(1), match.group(0)), template)
    name = _FORBIDDEN.sub("_", name).strip(" .")
    return name or source.stem


def taken_or_modified(taken_at: float | None, path: Path) -> datetime:
    """The capture time if known, otherwise the file's modified time."""
    return datetime.fromtimestamp(taken_at if taken_at is not None else path.stat().st_mtime)


def output_suffix(source: Path) -> str:
    """The extension of the copy: the source's own, except RAW files, which become JPEG."""
    return ".jpg" if source.suffix.lower() in RAW_EXTENSIONS else source.suffix


def _target(out_dir: Path, source: Path, stem: str) -> Path:
    """A path in `out_dir` named `stem` that does not exist yet."""
    suffix = output_suffix(source)
    candidate = out_dir / f"{stem}{suffix}"
    number = 2
    while candidate.exists():
        candidate = out_dir / f"{stem} ({number}){suffix}"
        number += 1
    return candidate


def _export_one(
    file: ImageFile, out_dir: Path, settings: WatermarkSettings, logo: Image.Image | None, number: int, highest: int
) -> Path:
    full = load_full(file.path)
    marked = apply_watermark(full.image, settings, logo)
    options: dict = {"format": full.format}
    if full.exif:
        options["exif"] = full.exif
    if full.icc:
        options["icc_profile"] = full.icc
    if full.format in _QUALITY_FORMATS:
        options["quality"] = settings.jpeg_quality
    stem = render_name(settings.name_template, file.path, number, highest, taken_or_modified(full.taken_at, file.path))
    target = _target(out_dir, file.path, stem)
    try:
        with target.open("xb") as handle:  # "x": never replace a file, even one created a moment ago
            marked.save(handle, **options)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return target


def export_watermarked(
    files: Iterable[ImageFile],
    out_dir: str | Path,
    settings: WatermarkSettings,
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
) -> ExportResult:
    """Write a watermarked copy of each image to `out_dir`, keeping its format and size.

    Copies are named by `settings.name_template`; {n} counts from `sequence_start` in list order.
    Existing files are never overwritten: a name already taken gets " (2)", " (3)"…
    A file whose size or mtime differs from `files` (it changed since it was listed) is not exported.
    One failure never stops the rest.
    Raises OSError if `out_dir` cannot be created, or the logo cannot be read,
    and ValueError if the name template is invalid.
    """
    if problem := template_problem(settings.name_template):
        raise ValueError(problem)
    files = list(files)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logo = load_logo(settings.logo_path) if settings.logo_path else None
    result = ExportResult()
    highest = settings.sequence_start + len(files) - 1  # sets the width of {n}
    for done, file in enumerate(files):
        if cancelled and cancelled():
            result.cancelled = True
            break
        if progress:
            progress(done, len(files))
        path = file.path
        if problem := _problem(file):
            result.failed.append((path, problem))
            continue
        try:
            number = settings.sequence_start + done
            result.written.append((path, _export_one(file, out_dir, settings, logo, number, highest)))
        except Exception as exc:  # one unreadable or unwritable photo must not stop the export
            result.failed.append((path, f"{type(exc).__name__}: {exc}"))
    else:
        if progress:
            progress(len(files), len(files))
    return result


def collect_images(paths: Iterable[str | Path]) -> tuple[list[ImageFile], Skipped]:
    """The image files in `paths`, as they are now: folders are searched with their subfolders.

    Order is kept and each file appears once. Paths that are not images, or cannot be read, are skipped.
    """
    found: list[ImageFile] = []
    skipped: Skipped = []
    seen: set[str] = set()

    def add(file: ImageFile) -> None:
        key = os.path.normcase(file.path.resolve())
        if key not in seen:
            seen.add(key)
            found.append(file)

    for path in map(Path, paths):
        if path.is_dir():
            for file in scan([path], skipped):
                add(file)
        elif path.suffix.lower() not in IMAGE_EXTENSIONS:
            skipped.append((path, "not an image file"))
        else:
            try:
                stat = path.stat()
            except OSError as exc:
                skipped.append((path, exc.strerror or str(exc)))
                continue
            add(ImageFile(path, stat.st_size, stat.st_mtime_ns))
    return found, skipped


# --- remembered settings ---------------------------------------------------


def settings_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or Path.home() / ".cache"
    return Path(base) / "dupimg" / "watermark.json"


def load_settings() -> tuple[WatermarkSettings, Path | None]:
    """The settings and output folder used last time; defaults for anything missing or invalid."""
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return WatermarkSettings(), None
    if not isinstance(data, dict):
        return WatermarkSettings(), None
    settings = WatermarkSettings()
    for spec in fields(WatermarkSettings):
        value, default = data.get(spec.name), getattr(settings, spec.name)
        if spec.name == "logo_path":
            ok = value is None or isinstance(value, str)
        elif isinstance(default, float):
            ok = isinstance(value, int | float) and not isinstance(value, bool)
        else:
            ok = type(value) is type(default)
        if ok:
            settings = replace(settings, **{spec.name: float(value) if isinstance(default, float) else value})
    if settings.anchor not in ANCHORS:
        settings = replace(settings, anchor=WatermarkSettings().anchor)
    out_dir = data.get("output_dir")
    return settings, Path(out_dir) if isinstance(out_dir, str) and out_dir else None


def save_settings(settings: WatermarkSettings, out_dir: Path | None) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(settings) | {"output_dir": str(out_dir) if out_dir else None}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
