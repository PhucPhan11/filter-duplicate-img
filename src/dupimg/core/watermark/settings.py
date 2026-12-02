"""What to stamp and how: the watermark settings, their checks, and remembering them between runs."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

ANCHORS = (
    "top-left", "top-center", "top-right",
    "middle-left", "middle-center", "middle-right",
    "bottom-left", "bottom-center", "bottom-right",
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class WatermarkSettings:
    # Logo watermark. Sizes and margins are fractions of the photo's shorter side.
    use_logo: bool = False
    logo_path: str | None = None
    logo_scale: float = 0.15  # the logo's longer side
    logo_opacity: float = 0.8
    logo_anchor: str = "bottom-right"
    logo_margin: float = 0.02  # gap to the photo's edge
    # Text watermark.
    use_text: bool = True
    text: str = ""
    text_size: float = 0.035  # text height
    text_color: str = "#ffffff"
    text_opacity: float = 0.8
    text_anchor: str = "bottom-right"
    text_margin: float = 0.02
    # The copies.
    jpeg_quality: int = 92
    name_template: str = "{name}"  # names of the copies; see naming.NAME_TOKENS
    sequence_start: int = 1  # the number {n} gives the first file

    @property
    def draws_logo(self) -> bool:
        return self.use_logo and bool(self.logo_path)


def settings_problem(settings: WatermarkSettings) -> str:
    """Why these settings would not mark anything as asked, or "" if they are fine."""
    if not settings.use_logo and not settings.use_text:
        return "Tick Logo watermark or Text watermark."
    if settings.use_logo and not settings.logo_path:
        return "Choose a logo file."
    if settings.use_text and not settings.text.strip():
        return "Type the watermark text."
    return ""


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
    data = _upgrade(data)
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
    for name in ("logo_anchor", "text_anchor"):
        if getattr(settings, name) not in ANCHORS:
            settings = replace(settings, **{name: "bottom-right"})
    out_dir = data.get("output_dir")
    return settings, Path(out_dir) if isinstance(out_dir, str) and out_dir else None


def _upgrade(data: dict) -> dict:
    """Read settings saved before the logo and the text had their own placement and switches."""
    data = dict(data)
    for old in ("opacity", "anchor", "margin"):
        if old in data:
            value = data.pop(old)
            for mark in ("logo", "text"):
                data.setdefault(f"{mark}_{old}", value)
    if "use_logo" not in data:
        data["use_logo"] = isinstance(data.get("logo_path"), str) and bool(data["logo_path"])
    if "use_text" not in data:
        text = data.get("text")
        data["use_text"] = isinstance(text, str) and bool(text.strip()) or not data["use_logo"]
    return data


def save_settings(settings: WatermarkSettings, out_dir: Path | None) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(settings) | {"output_dir": str(out_dir) if out_dir else None}
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
