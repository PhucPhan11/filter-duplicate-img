"""Names for the exported copies, from a template such as "Wedding_{date}_{n}"."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from ..imaging.scanner import RAW_EXTENSIONS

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
