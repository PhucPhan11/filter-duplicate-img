"""Builds dist/dupimg/, a folder with dupimg.exe that needs no Python:

    uv run --group build pyinstaller packaging/dupimg.spec
"""

import shutil
import sys
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement
from PyInstaller.utils.hooks import collect_data_files

# The optional AI packages are left out, even when they are installed where this runs.
AI_PACKAGES = ["onnxruntime", "mediapipe", "cv2", "matplotlib"]

analysis = Analysis(
    ["launch.py"],
    datas=collect_data_files("dupimg"),  # the logos and the AI weights
    excludes=[*AI_PACKAGES, "tkinter"],
)
exe = EXE(PYZ(analysis.pure), analysis.scripts, exclude_binaries=True, name="dupimg", console=False)
folder = COLLECT(exe, analysis.binaries, analysis.datas, name="dupimg")


def shipped_packages(name: str = "dupimg", found: dict | None = None) -> dict:
    """The packages dupimg needs, and the ones those need, without the optional extras."""
    found = {} if found is None else found
    for line in metadata.requires(name) or []:
        needed = Requirement(line)
        if needed.name not in found and (needed.marker is None or needed.marker.evaluate({"extra": ""})):
            found[needed.name] = metadata.distribution(needed.name)
            shipped_packages(needed.name, found)
    return found


def add_licences(target: Path) -> None:
    """Put the licence texts of everything in the folder next to dupimg.exe."""
    target.mkdir()
    shutil.copy2(Path(sys.base_prefix) / "LICENSE.txt", target / "Python.txt")
    lines = [
        "dupimg.exe includes the packages below. Their full licences are in the folders here, along with those of",
        "the libraries inside a package. pillow-heif, for one, includes x265, which is under the GPLv2.",
        "",
        f"Python {sys.version.split()[0]}: see Python.txt",
    ]
    for name, package in sorted(shipped_packages().items(), key=lambda item: item[0].lower()):
        licence = package.metadata["License-Expression"] or "see its folder"
        lines.append(f"{name} {package.version}: {licence}, https://pypi.org/project/{name}/")
        for file in package.files or []:
            if ".dist-info" in file.parts[0] and any(word in file.name.lower() for word in ("licen", "copying", "notice")):
                (target / name).mkdir(exist_ok=True)
                shutil.copy2(file.locate(), target / name / file.name)
    (target / "README.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


add_licences(Path(DISTPATH) / "dupimg" / "licenses")
