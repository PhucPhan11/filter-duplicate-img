"""The command-line preview: python -m dupimg.core"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import make_picture
from dupimg.core.dedupe import cli
from dupimg.core.ai.analysis import Analysis
from dupimg.core.dedupe.cache import default_cache_path
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.pipeline import ScanResult
from dupimg.core.imaging.scanner import ImageFile


@pytest.fixture
def run(monkeypatch, capsys):
    def run_cli(*args) -> str:
        monkeypatch.setattr(sys, "argv", ["dupimg.core", *map(str, args)])
        cli.main()
        return capsys.readouterr().out

    return run_cli


def marked(output: str, mark: str) -> set[str]:
    return {Path(line.split()[-1]).name for line in output.splitlines() if line.strip().startswith(mark + " ")}


def fake_photo(name: str, sharpness: float | None, phash: int = 0) -> HashedImage:
    found = None if sharpness is None else Analysis(b"", sharpness, 0.0, 0.0, 6.0, 0, 0.0, 0.0)
    return HashedImage(ImageFile(Path(name), 2048, 0), None, phash, 100, 100, found)


def test_preview_lists_what_to_keep_and_remove_without_touching_files(library, run):
    before = {path: path.read_bytes() for path in library["root"].rglob("*") if path.is_file()}
    output = run(library["root"])
    keep, remove = marked(output, "keep"), marked(output, "remove")
    assert len(keep) == 1 and keep < {"base.png", "copy.png"}
    assert keep | remove == {"base.png", "copy.png", "resized.png", "recompressed.jpg", "rotated.jpg"}
    assert "Group 1: similar" in output
    assert "6 images, 1 group," in output and "1 skipped" in output
    assert f"skipped {library['broken']}: UnidentifiedImageError" in output
    assert {path: path.read_bytes() for path in library["root"].rglob("*") if path.is_file()} == before


@pytest.mark.parametrize(("threshold", "groups"), [(2, "0 groups"), (3, "1 group,")])
def test_threshold_option_decides_which_photos_are_grouped(run, monkeypatch, threshold, groups):
    photos = [fake_photo("a.jpg", None), fake_photo("b.jpg", None, phash=0b111)]  # 3 bits apart
    monkeypatch.setattr(cli, "run_scan", lambda *_args, **_kwargs: ScanResult(photos))
    assert groups in run("photos", "--no-cache", "--threshold", threshold)


def test_no_cache_option_leaves_no_cache_behind(library, run):
    run(library["root"], "--no-cache")
    assert not default_cache_path().exists()
    run(library["root"])
    assert default_cache_path().exists()


def test_cache_is_closed_when_the_scan_fails(library, run, monkeypatch):
    def fail(*_args, **_kwargs):
        raise RuntimeError("scan failed")

    monkeypatch.setattr(cli, "run_scan", fail)
    with pytest.raises(RuntimeError, match="scan failed"):
        run(library["root"])
    default_cache_path().unlink()  # Windows refuses to delete a database that is still open


def test_ai_option_explains_how_to_install_missing_packages(library, run, monkeypatch, capsys):
    monkeypatch.setattr(cli.ai, "installed", lambda: False)
    with pytest.raises(SystemExit) as stopped:
        run(library["root"], "--ai")
    assert stopped.value.code == 2
    assert "uv sync --extra ai" in capsys.readouterr().err


def test_ai_output_shows_download_progress_scores_and_flaws(run, monkeypatch):
    def scan(_folders, _cache, progress, analyze):
        assert analyze
        progress("downloading", 512, 1024)
        progress("downloading", 1024, 1024)
        progress("hashing", 2, 2)
        return ScanResult([fake_photo("sharp.jpg", 100), fake_photo("soft.jpg", 10)])

    monkeypatch.setattr(cli.ai, "installed", lambda: True)
    monkeypatch.setattr(cli, "run_scan", scan)
    output = run("photos", "--ai", "--no-cache")
    assert "512 B / 1.0 KB" in output and "1.0 KB / 1.0 KB\n" in output
    assert "hashing" not in output
    sharp, soft = (next(line for line in output.splitlines() if name in line) for name in ("sharp.jpg", "soft.jpg"))
    assert "keep" in sharp and sharp.endswith("score  6.00")
    assert "remove" in soft and soft.endswith("(blurry)")


def test_scores_are_left_out_when_one_photo_was_not_analysed(run, monkeypatch):
    result = ScanResult([fake_photo("a.jpg", 100), fake_photo("b.jpg", None)])
    monkeypatch.setattr(cli, "run_scan", lambda *_args, **_kwargs: result)
    output = run("photos", "--no-cache")
    assert marked(output, "keep") == {"a.jpg"} and "score" not in output


@pytest.mark.parametrize(("encoding", "shown"), [("cp1252", r"\u1ea3nh.png"), ("utf-8", "ảnh.png")])
def test_vietnamese_file_names_print_in_any_output_encoding(tmp_path, encoding, shown):
    folder = tmp_path / "photos"
    folder.mkdir()
    make_picture(1).save(folder / "ảnh.png")
    shutil.copy2(folder / "ảnh.png", folder / "copy.png")
    done = subprocess.run(
        [sys.executable, "-m", "dupimg.core", str(folder), "--no-cache"],
        env={**os.environ, "PYTHONIOENCODING": encoding},
        capture_output=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr.decode(encoding, "replace")
    output = done.stdout.decode(encoding)
    assert shown in output and "1 group," in output


def test_python_dash_m_dupimg_core_runs_the_cli(monkeypatch):
    import runpy

    ran = []
    monkeypatch.setattr(cli, "main", lambda: ran.append(True))
    runpy.run_module("dupimg.core", run_name="__main__")
    assert ran == [True]


def test_ai_output_lists_blurry_photos_that_are_in_no_group(run, monkeypatch):
    photos = [fake_photo(f"{index}.jpg", 100, phash=0xFF << (8 * index)) for index in range(6)]
    result = ScanResult([*photos, fake_photo("soft.jpg", 20, phash=0x0F0F)])
    monkeypatch.setattr(cli, "run_scan", lambda *_args, **_kwargs: result)
    output = run("photos", "--no-cache", "--threshold", "0")
    assert "Blurry photos in no group (1), none marked:" in output
    assert next(line for line in output.splitlines() if "soft.jpg" in line).strip().startswith("check   20% as sharp")

    monkeypatch.setattr(cli, "run_scan", lambda *_args, **_kwargs: ScanResult(photos))
    assert "Blurry" not in run("photos", "--no-cache", "--threshold", "0")
