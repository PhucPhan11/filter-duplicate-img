"""The check that CI runs on the built package and .exe: dupimg --self-test REPORT [PHOTOS]"""

import os
import sys

import pytest
from PIL import Image

from conftest import make_picture
from dupimg import selftest
from dupimg.__main__ import main
from dupimg.core.watermark import export, presets

pytestmark = pytest.mark.usefixtures("no_desktop", "qapp")


@pytest.fixture
def self_test(tmp_path, monkeypatch):
    """Runs it as the command line does; returns the exit code and the report."""

    def run(*photos) -> tuple[int, str]:
        report = tmp_path / "report.txt"
        monkeypatch.setattr(sys, "argv", ["dupimg", "--self-test", str(report), *map(str, photos)])
        with pytest.raises(SystemExit) as stopped:
            main()
        return stopped.value.code, report.read_text(encoding="utf-8")

    return run


@pytest.fixture
def skip(monkeypatch):
    """Leave out slow checks a test does not need. The first test runs them all."""

    def skip_checks(*names) -> None:
        for name in names:
            monkeypatch.setattr(selftest, f"_check_{name}", lambda _folder: None)

    return skip_checks


def results(report: str) -> dict[str, bool]:
    """Whether each check passed, by its name."""
    lines = [line.split(maxsplit=1) for line in report.splitlines() if line.startswith(("ok ", "FAILED "))]
    return {name: word == "ok" for word, name in lines}


def test_a_working_copy_passes_and_leaves_the_users_folder_alone(self_test, monkeypatch):
    monkeypatch.setattr(export, "_WORKERS", 2)
    before = os.environ["LOCALAPPDATA"]
    code, report = self_test()
    assert results(report) == {"data files": True, "scan": True, "watermark export": True, "main window": True}
    assert code == 0 and report.endswith("Self-test passed.\n")
    assert os.environ["LOCALAPPDATA"] == before and os.listdir(before) == []


def test_missing_logos_are_reported_and_the_other_checks_still_run(self_test, skip, tmp_path, monkeypatch):
    skip("scan")
    monkeypatch.setattr(presets, "BUILT_IN_DIR", tmp_path / "missing")
    code, report = self_test()
    assert results(report) == {"data files": False, "scan": True, "watermark export": False, "main window": True}
    assert code == 1 and "no built-in logo was found" in report and report.endswith("Self-test failed.\n")


def test_missing_heic_support_is_reported(self_test, skip, monkeypatch):
    skip("export", "window")
    Image.init()
    monkeypatch.delitem(Image.EXTENSION, ".heic")  # as when the library was left out of the build
    code, report = self_test()
    assert code == 1 and not results(report)["scan"] and ".heic" in report


def test_sample_photos_are_scanned_and_exported(self_test, skip, tmp_path):
    skip("scan", "export", "window")
    photos = tmp_path / "photos"
    photos.mkdir()
    make_picture(1).save(photos / "good.jpg")
    code, report = self_test(photos)
    assert code == 0 and results(report)[f"photos in {photos}"]
    assert os.listdir(photos) == ["good.jpg"]

    (photos / "broken.arw").write_bytes(b"not a photo")
    code, report = self_test(photos)
    assert code == 1 and "broken.arw" in report


def test_the_self_test_works_without_localappdata(self_test, skip, monkeypatch):
    skip("scan", "export")
    monkeypatch.delenv("LOCALAPPDATA")
    assert self_test()[0] == 0
    assert "LOCALAPPDATA" not in os.environ
