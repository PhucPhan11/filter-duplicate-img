"""Logos ready to pick: the ones that come with the app, and the ones the user saved on this computer."""

from __future__ import annotations

import filecmp
from dataclasses import dataclass
from pathlib import Path

from send2trash import send2trash

from .settings import settings_path

LOGO_EXTENSIONS = (".png", ".webp", ".jpg", ".jpeg", ".bmp", ".gif", ".tif", ".tiff")
BUILT_IN_DIR = Path(__file__).with_name("logos")
# Built-in logos are remembered by name, not by path, so the choice survives moving the app.
_BUILT_IN = "builtin:"


@dataclass(frozen=True, slots=True)
class LogoPreset:
    name: str
    logo_path: str  # the value for WatermarkSettings.logo_path; `logo_file` gives the real file
    built_in: bool


def presets_dir() -> Path:
    """Where the user's own presets are kept."""
    return settings_path().with_name("logos")


def logo_file(logo_path: str | Path) -> Path:
    """The file behind a `WatermarkSettings.logo_path`."""
    text = str(logo_path)
    return BUILT_IN_DIR / text.removeprefix(_BUILT_IN) if text.startswith(_BUILT_IN) else Path(text)


def presets() -> list[LogoPreset]:
    """The built-in logos, then the user's own, each by name."""
    built_in = [LogoPreset(path.stem, _BUILT_IN + path.name, True) for path in _logos_in(BUILT_IN_DIR)]
    return built_in + [LogoPreset(path.stem, str(path), False) for path in _logos_in(presets_dir())]


def _logos_in(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    found = (path for path in folder.iterdir() if path.suffix.lower() in LOGO_EXTENSIONS and path.is_file())
    return sorted(found, key=lambda path: path.name.casefold())


def save_preset(source: str | Path) -> LogoPreset:
    """Copy a logo into the user's presets, so it stays available if the original goes away.

    A logo that is already a preset is not copied again. No preset is ever overwritten:
    a name already taken gets " (2)", " (3)"… Raises OSError if the file cannot be copied.
    """
    source = Path(source)
    known = presets()
    for preset in known:
        if filecmp.cmp(source, logo_file(preset.logo_path), shallow=False):
            return preset
    taken = {preset.name.casefold() for preset in known}
    name, number = source.stem, 2
    while name.casefold() in taken:
        name = f"{source.stem} ({number})"
        number += 1

    data = source.read_bytes()
    target = presets_dir() / f"{name}{source.suffix}"
    target.parent.mkdir(parents=True, exist_ok=True)
    handle = target.open("xb")  # "x": never replace a file, even one created a moment ago
    try:
        with handle:
            handle.write(data)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return LogoPreset(name, str(target), False)


def remove_preset(preset: LogoPreset) -> None:
    """Send the user's copy to the Recycle Bin: it may be the only one left."""
    if preset.built_in:
        raise ValueError("A logo that comes with the app cannot be removed.")
    send2trash(preset.logo_path)
