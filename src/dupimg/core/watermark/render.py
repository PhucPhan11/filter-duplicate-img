"""Drawing the logo and text marks onto an image."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .settings import ANCHORS, WatermarkSettings

# Modes kept as they are; anything else is saved as RGB, or RGBA if it has transparency.
_KEPT_MODES = {"RGB", "RGBA", "CMYK", "L", "LA"}


@lru_cache(maxsize=16)
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size)


def load_logo(path: str | Path) -> Image.Image:
    with Image.open(path) as logo:
        return logo.convert("RGBA")


@dataclass(slots=True)
class _Mark:
    layer: Image.Image  # RGBA, already at its final size and opacity
    anchor: str
    margin: int


def _marks(size: tuple[int, int], settings: WatermarkSettings, logo: Image.Image | None) -> list[_Mark]:
    """The logo and the text as separate layers, in drawing order (logo first)."""
    short = min(size)
    marks = []
    if settings.use_logo and logo is not None:
        longest = max(1, round(settings.logo_scale * short))
        ratio = longest / max(logo.size)
        layer = logo.resize(
            (max(1, round(logo.width * ratio)), max(1, round(logo.height * ratio))), Image.Resampling.LANCZOS
        )
        marks.append(_Mark(_faded(layer, settings.logo_opacity), settings.logo_anchor, round(settings.logo_margin * short)))
    text = settings.text.strip()
    if settings.use_text and text:
        font = _font(max(6, round(settings.text_size * short)))
        left, top, right, bottom = font.getbbox(text)
        layer = Image.new("RGBA", (max(1, right - left), max(1, bottom - top)), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((-left, -top), text, font=font, fill=settings.text_color)
        marks.append(_Mark(_faded(layer, settings.text_opacity), settings.text_anchor, round(settings.text_margin * short)))
    return marks


def _faded(layer: Image.Image, opacity: float) -> Image.Image:
    alpha = max(0.0, min(1.0, opacity))
    layer = layer.copy()
    layer.putalpha(layer.getchannel("A").point(lambda a: round(a * alpha)))
    return layer


def apply_watermark(image: Image.Image, settings: WatermarkSettings, logo: Image.Image | None = None) -> Image.Image:
    """Return a copy of `image` with the ticked marks, each at its own anchor, margin and opacity.

    Marks that share an anchor are stacked, logo above text, using the first one's margin.
    Sizes are relative to the photo, so the marks look the same on small and large photos.
    """
    marks = _marks(image.size, settings, logo)
    if not marks:
        return image.copy()
    width, height = image.size
    gap = round(0.01 * min(width, height))
    result = image.convert("RGBA")
    groups: dict[str, list[_Mark]] = {}
    for mark in marks:
        groups.setdefault(mark.anchor if mark.anchor in ANCHORS else "bottom-right", []).append(mark)
    for anchor, group in groups.items():
        vertical, horizontal = anchor.split("-")
        block_w = max(mark.layer.width for mark in group)
        block_h = sum(mark.layer.height for mark in group) + gap * (len(group) - 1)
        x0 = _place(horizontal, width, block_w, group[0].margin, ("left", "center"))
        y = _place(vertical, height, block_h, group[0].margin, ("top", "middle"))
        for mark in group:
            x = x0 + _place(horizontal, block_w, mark.layer.width, 0, ("left", "center"))
            _composite(result, mark.layer, x, y)
            y += mark.layer.height + gap

    if image.mode in _KEPT_MODES:
        return result if image.mode == "RGBA" else result.convert(image.mode)
    has_alpha = "A" in image.getbands() or "transparency" in image.info
    return result if has_alpha else result.convert("RGB")


def _composite(base: Image.Image, layer: Image.Image, x: int, y: int) -> None:
    """Blend `layer` onto `base` at (x, y), cutting off whatever falls outside."""
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(layer.width, base.width - x), min(layer.height, base.height - y)
    if right > left and bottom > top:
        base.alpha_composite(layer.crop((left, top, right, bottom)), (x + left, y + top))


def _place(where: str, space: int, size: int, margin: int, before: tuple[str, str]) -> int:
    """Offset of something `size` long inside `space`: at the start, centred, or at the end."""
    if where == before[0]:
        return margin
    if where == before[1]:
        return (space - size) // 2
    return space - margin - size
