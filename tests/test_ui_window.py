"""Scan, review and remove in the real main window, with no display.

Dialogs and the Recycle Bin are the only fakes, except where a test needs a
scan that stops at a chosen point.
"""

import sys
import threading
from pathlib import Path

import pytest
from PIL import Image
from PySide6 import QtWidgets
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QListWidget, QPushButton

from conftest import make_picture
from dupimg.__main__ import main
from dupimg.core import actions
from dupimg.core.ai import models
from dupimg.core.ai.analysis import Analysis
from dupimg.core.hashing import HashedImage
from dupimg.core.pipeline import ScanCancelled, ScanResult
from dupimg.core.scanner import ImageFile
from dupimg.core.watermark import ExportResult, WatermarkSettings
from dupimg.ui import dialogs, scan_settings
from dupimg.ui import worker as worker_module
from dupimg.ui.image_card import THUMB_SIZE, ImageCard
from dupimg.ui.main_window import MainWindow

pytestmark = pytest.mark.usefixtures("no_desktop")

# Two pairs that join into one group at a high threshold. A is the best file, then B, C, D.
A, B, C, D = (Path(f"{name}.jpg") for name in "abcd")


def photo(path: Path, size: int, phash: int, aesthetic: float | None = None) -> HashedImage:
    found = None if aesthetic is None else Analysis(b"", 100.0, 0.0, 0.0, aesthetic, 0, 0.0, 0.0)
    return HashedImage(ImageFile(path, size, 0), None, phash, 100, 100, found)


def two_pairs() -> ScanResult:
    return ScanResult([photo(A, 4096, 0), photo(B, 3072, 1), photo(C, 2048, 0xFFF), photo(D, 1024, 0x1FFF)])


class SlowScan:
    """A scan that runs until it is cancelled or released."""

    def __init__(self, result: ScanResult | None = None) -> None:
        self.result = result or ScanResult()
        self.started, self.release = threading.Event(), threading.Event()
        self.cancelled = False

    def __call__(self, _folders, _cache, report, cancel, analyze=False):
        report("scanning", 5, 0)
        self.started.set()
        while not self.release.wait(0.01):
            if cancel():
                self.cancelled = True
                raise ScanCancelled
        return self.result


@pytest.fixture
def window(qtbot, monkeypatch):
    monkeypatch.setattr(scan_settings.ai, "installed", lambda: True)
    made = MainWindow()
    qtbot.addWidget(made)
    made.show()
    return made


def button(window: MainWindow, text: str) -> QPushButton:
    return next(found for found in window.findChildren(QPushButton) if found.text() == text)


def totals(window: MainWindow) -> str:
    return window._summary.findChild(QLabel).text()


def cards(window: MainWindow) -> dict[str, ImageCard]:
    return {card.path.name: card for card in window._group_view._cards.values()}


def marked(window: MainWindow) -> set[str]:
    return {path.name for path in window._session.marked}


def choose_folder(window: MainWindow, folder) -> None:
    window._folder_picker.findChild(QListWidget).addItem(str(folder))


def wait_for_scan(qtbot, window: MainWindow) -> None:
    qtbot.waitUntil(lambda: window._worker is None, timeout=20000)


def scan(qtbot, window: MainWindow, folder="photos") -> None:
    if not window._folder_picker.folders():
        choose_folder(window, folder)
    window._scan_button.click()
    wait_for_scan(qtbot, window)


def scan_fake(qtbot, window: MainWindow, monkeypatch, result: ScanResult) -> None:
    monkeypatch.setattr(worker_module, "run_scan", lambda *_args, **_kwargs: result)
    scan(qtbot, window)


def set_threshold(window: MainWindow, value: int) -> None:
    window._settings._threshold._slider.setValue(value)


# --- scanning --------------------------------------------------------------


def test_scan_shows_the_groups_and_the_skipped_files(qtbot, window, library, monkeypatch):
    shown = []
    monkeypatch.setattr(dialogs, "show_skipped", lambda _parent, skipped: shown.append(skipped))
    scan(qtbot, window, library["root"])
    assert window.statusBar().currentMessage() == "Scanned 6 images, found 1 duplicate group."
    assert totals(window).startswith("1 group · 4 files marked for removal")
    assert set(cards(window)) == {"base.png", "copy.png", "resized.png", "recompressed.jpg", "rotated.jpg"}
    button(window, "1 file skipped").click()
    assert [path for path, _reason in shown[0]] == [library["broken"]]


@pytest.mark.parametrize("count", [5, 13, 100])
def test_filling_the_group_list_after_a_scan_raises_no_error(qtbot, window, monkeypatch, count):
    # Filling the list can resize it before every row exists; pytest-qt reports errors raised there.
    photos = [photo(Path(f"{index}-{copy}.jpg"), 1024, index * 0x0101_0101_0101) for index in range(count) for copy in "ab"]
    set_threshold(window, 0)
    scan_fake(qtbot, window, monkeypatch, ScanResult(photos))
    assert window._group_list.count() == count
    scan_fake(qtbot, window, monkeypatch, ScanResult(photos[:4]))
    assert window._group_list.count() == 2


def test_cancelled_scan_keeps_the_last_review_and_frees_the_controls(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    slow = SlowScan()
    monkeypatch.setattr(worker_module, "run_scan", slow)
    window._scan_button.click()
    assert slow.started.wait(5)
    qtbot.waitUntil(lambda: window.statusBar().currentMessage() == "Found 5 images…")
    assert window._progress.isVisible() and not window._folder_picker.isEnabled()
    assert not window._settings._ai_box.isEnabled() and not window._settings._threshold._slider.isEnabled()

    button(window, "Cancel").click()
    assert not window._scan_button.isEnabled()  # cannot be cancelled twice
    wait_for_scan(qtbot, window)
    assert slow.cancelled and window.statusBar().currentMessage() == "Scan cancelled."
    assert window._scan_button.text() == "Scan" and window._scan_button.isEnabled()
    assert not window._progress.isVisible() and window._folder_picker.isEnabled()
    assert marked(window) == {"b.jpg", "d.jpg"}


def test_files_cannot_be_removed_while_a_new_scan_is_running(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    trash = button(window, "Move to Recycle Bin")
    assert trash.isEnabled()
    slow = SlowScan(two_pairs())
    monkeypatch.setattr(worker_module, "run_scan", slow)
    window._scan_button.click()
    assert slow.started.wait(5)
    assert not trash.isEnabled()
    slow.release.set()
    wait_for_scan(qtbot, window)
    assert trash.isEnabled()


def test_failed_scan_shows_the_error_and_can_be_tried_again(qtbot, window, monkeypatch):
    shown = []
    monkeypatch.setattr(dialogs, "show_scan_error", lambda _parent, message: shown.append(message))

    def fail(*_args, **_kwargs):
        raise OSError("drive was unplugged")

    monkeypatch.setattr(worker_module, "run_scan", fail)
    scan(qtbot, window)
    assert shown == ["OSError: drive was unplugged"]
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    assert totals(window).startswith("2 groups")


def test_closing_the_window_stops_a_running_scan(qtbot, window, monkeypatch):
    slow = SlowScan()
    monkeypatch.setattr(worker_module, "run_scan", slow)
    choose_folder(window, "photos")
    window._scan_button.click()
    assert slow.started.wait(5)
    worker = window._worker
    assert window.close()
    assert slow.cancelled and worker.isFinished()


def test_scan_without_a_folder_asks_for_one(qtbot, window, monkeypatch):
    scanned = []
    monkeypatch.setattr(worker_module, "run_scan", lambda folders, *_args, **_kwargs: scanned.append(folders) or ScanResult())
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: "")
    window._scan_button.click()
    assert window._worker is None and scanned == []

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: "C:/photos")
    window._scan_button.click()
    wait_for_scan(qtbot, window)
    assert scanned == [["C:/photos"]]


@pytest.mark.parametrize("accepted", [False, True])
def test_ai_scan_starts_only_if_the_model_download_is_accepted(qtbot, window, monkeypatch, accepted):
    scans, asked = [], []

    def record(_folders, _cache, _report, _cancel, analyze):
        scans.append(analyze)
        return ScanResult()

    monkeypatch.setattr(worker_module, "run_scan", record)
    monkeypatch.setattr(models, "missing", lambda: [models.CLIP])
    monkeypatch.setattr(dialogs, "confirm_model_download", lambda _parent, missing: asked.append(missing) or accepted)
    window._settings._ai_box.setChecked(True)
    scan(qtbot, window)
    assert asked == [[models.CLIP]] and scans == ([True] if accepted else [])


def test_rescan_shows_the_new_picture_of_a_changed_file(qtbot, window, tmp_path):
    folder = tmp_path / "photos"
    folder.mkdir()
    pair = (folder / "a.png", folder / "b.png")

    def shown_colour() -> tuple:
        pixmap = cards(window)["a.png"].thumbnail.pixmap()
        return () if pixmap.isNull() else pixmap.toImage().pixelColor(THUMB_SIZE // 2, 5).getRgb()[:3]

    for path in pair:
        Image.new("RGB", (400, 400), (200, 0, 0)).save(path)
    scan(qtbot, window, folder)
    qtbot.waitUntil(lambda: shown_colour() == (200, 0, 0))

    for path in pair:
        Image.new("RGB", (400, 400), (0, 0, 200)).save(path)
    scan(qtbot, window)
    qtbot.waitUntil(lambda: shown_colour() == (0, 0, 200), timeout=3000)


# --- review ----------------------------------------------------------------


def test_choices_and_the_selected_group_survive_a_threshold_change(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    window._group_list.setCurrentRow(1)
    assert set(cards(window)) == {"c.jpg", "d.jpg"}
    cards(window)["d.jpg"]._toggle.click()
    assert marked(window) == {"b.jpg"} and totals(window).startswith("2 groups · 1 file marked")

    set_threshold(window, 2)
    assert set(cards(window)) == {"c.jpg", "d.jpg"} and marked(window) == {"b.jpg"}
    set_threshold(window, 16)  # both pairs join
    assert window._group_list.count() == 1 and marked(window) == {"b.jpg", "c.jpg"}
    assert not cards(window)["d.jpg"]._toggle.isChecked()


def test_the_last_kept_file_cannot_be_marked(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    toggle = cards(window)["a.jpg"]._toggle
    toggle.click()
    assert marked(window) == {"b.jpg", "d.jpg"}
    assert not toggle.isChecked() and toggle.text() == "Keep"
    assert "At least one file" in window.statusBar().currentMessage()


def test_keep_all_changes_only_the_group_on_screen(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    button(window, "Keep all in this group").click()
    assert marked(window) == {"d.jpg"}
    assert not any(card._toggle.isChecked() for card in cards(window).values())


def test_late_signals_are_ignored_when_no_group_is_selected(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    window._group_list.setCurrentRow(-1)
    window._group_view.remove_toggled.emit(A, True)
    window._group_view.keep_all_requested.emit()
    assert marked(window) == {"b.jpg", "d.jpg"}


def test_settings_do_nothing_before_the_first_scan(window):
    set_threshold(window, 3)
    window._settings._ai_box.setChecked(True)
    assert window._settings._scene.isVisible()
    assert totals(window) == "" and window.statusBar().currentMessage() == ""


def test_ai_option_asks_for_a_new_scan_when_the_photos_were_not_analysed(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    window._settings._ai_box.setChecked(True)
    assert "Press Scan again" in window.statusBar().currentMessage()
    assert totals(window).startswith("2 groups")


def test_ai_option_and_scene_slider_change_the_groups(qtbot, window, monkeypatch):
    result = ScanResult([photo(A, 4096, 0, 5.0), photo(B, 2048, 0xFFFF_FFFF, 6.0)], scene_pairs=[(A, B, 0.95)])
    monkeypatch.setattr(models, "missing", lambda: [])
    window._settings._ai_box.setChecked(True)
    scan_fake(qtbot, window, monkeypatch, result)
    assert [group.kind for group in window._session.groups] == ["scene"]
    assert window._session.groups[0].keeper.file.path == B

    window._settings._scene._slider.setValue(96)
    assert totals(window) == "No duplicate groups."
    window._settings._scene._slider.setValue(90)
    assert totals(window).startswith("1 group")
    window._settings._ai_box.setChecked(False)
    assert totals(window) == "No duplicate groups." and not window._settings._scene.isVisible()


# --- removal ---------------------------------------------------------------


def test_declining_removal_changes_nothing(qtbot, window, library, monkeypatch):
    asked = []
    monkeypatch.setattr(dialogs, "confirm_removal", lambda _parent, count, size: asked.append((count, size)) and False)
    scan(qtbot, window, library["root"])
    expected = (4, sum(path.stat().st_size for path in window._session.marked))
    button(window, "Move to Recycle Bin").click()  # conftest fails the test if the Recycle Bin is used
    assert asked == [expected] and len(marked(window)) == 4


def test_partly_failed_removal_reports_the_failure_and_updates_the_review(qtbot, window, library, monkeypatch):
    sent, reports = [], []

    def recycle(path: str) -> None:
        if path == str(library["resized"]):
            raise PermissionError("in use")
        sent.append(Path(path))

    monkeypatch.setattr(actions, "send2trash", recycle)
    monkeypatch.setattr(dialogs, "confirm_removal", lambda *_: True)
    monkeypatch.setattr(dialogs, "show_failed_removals", lambda _parent, result: reports.append(result.failed))
    scan(qtbot, window, library["root"])
    expected = set(window._session.marked) - {library["resized"]}
    button(window, "Move to Recycle Bin").click()
    assert set(sent) == expected and reports == [[(library["resized"], "in use")]]
    assert window.statusBar().currentMessage() == "Moved 3 files to the Recycle Bin."
    assert totals(window) == "No duplicate groups." and cards(window) == {}
    assert not button(window, "Move to Recycle Bin").isEnabled()


def test_removal_leaves_the_files_the_user_chose_to_keep(qtbot, window, library, monkeypatch):
    sent = []
    monkeypatch.setattr(actions, "send2trash", lambda path: sent.append(Path(path).name))
    monkeypatch.setattr(dialogs, "confirm_removal", lambda *_: True)
    make_picture(1).resize((500, 375)).save(library["root"] / "medium.png")
    scan(qtbot, window, library["root"])
    cards(window)["medium.png"]._toggle.click()
    cards(window)["resized.png"]._toggle.click()
    button(window, "Move to Recycle Bin").click()
    assert len(sent) == 3 and not {"medium.png", "resized.png"} & set(sent)
    assert {"medium.png", "resized.png"} < set(cards(window)) and marked(window) == set()


# --- startup ---------------------------------------------------------------


def test_starting_the_app_shows_the_main_window_and_returns_its_exit_code(qapp, monkeypatch):
    shown = []

    class App:
        def __init__(self, argv):
            assert argv == sys.argv

        def exec(self) -> int:
            windows = [widget for widget in QApplication.topLevelWidgets() if isinstance(widget, MainWindow)]
            shown.extend(widget.windowTitle() for widget in windows if widget.isVisible())
            for widget in windows:
                widget.close()
            return 7

    with monkeypatch.context() as patch, pytest.raises(SystemExit) as stopped:
        patch.setattr(QtWidgets, "QApplication", App)  # only one real QApplication can exist
        main()
    assert shown == ["Duplicate Image Filter"] and stopped.value.code == 7


# --- watermark export --------------------------------------------------------


def wait_for_export(qtbot, window: MainWindow) -> None:
    qtbot.waitUntil(lambda: window._export_worker is None, timeout=20000)


def answer_export(monkeypatch, settings: WatermarkSettings | None, out_dir: Path | None, asked=None):
    def ask(_parent, preview, saved, saved_dir):
        if asked is not None:
            asked.append((preview, saved, saved_dir))
        return None if settings is None else (settings, out_dir)

    monkeypatch.setattr(dialogs, "ask_watermark_export", ask)


def test_export_writes_a_watermarked_copy_of_every_kept_photo(qtbot, window, library, monkeypatch, tmp_path):
    export = button(window, "Export with watermark…")
    assert not export.isEnabled()
    scan(qtbot, window, library["root"])
    cards(window)["copy.png"]._toggle.click()  # keep one of the suggested removals
    out_dir = tmp_path / "out"
    asked = []
    answer_export(monkeypatch, WatermarkSettings(text="© me"), out_dir, asked)
    export.click()
    wait_for_export(qtbot, window)

    # The preview is the selected group's keeper; nothing was remembered yet.
    assert asked == [(window._session.groups[0].keeper.file.path, WatermarkSettings(), None)]
    kept = {"base.png", "copy.png", "other.png"} - marked(window)
    assert sorted(path.name for path in out_dir.iterdir()) == sorted(kept)
    assert window.statusBar().currentMessage() == f"Exported {len(kept)} photos to {out_dir}."
    assert window._scan_button.text() == "Scan" and export.isEnabled()

    # The next export starts from the choices made this time.
    answer_export(monkeypatch, None, None, asked)
    export.click()
    assert asked[-1][1:] == (WatermarkSettings(text="© me"), out_dir)


def test_cancelling_the_export_dialog_writes_nothing(qtbot, window, monkeypatch, tmp_path):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    answer_export(monkeypatch, None, None)
    button(window, "Export with watermark…").click()
    assert window._export_worker is None and window._scan_button.text() == "Scan"


def test_scan_and_removal_wait_while_an_export_runs_and_it_can_be_cancelled(qtbot, window, monkeypatch, tmp_path):
    from dupimg.ui import export_worker

    scan_fake(qtbot, window, monkeypatch, two_pairs())
    started, release = threading.Event(), threading.Event()

    def slow_export(images, _out_dir, _settings, report, cancelled):
        report(0, len(images))
        started.set()
        while not cancelled():
            release.wait(0.01)
        return ExportResult(cancelled=True)

    monkeypatch.setattr(export_worker, "export_watermarked", slow_export)
    answer_export(monkeypatch, WatermarkSettings(text="x"), tmp_path)
    export = button(window, "Export with watermark…")
    export.click()
    assert started.wait(5)
    assert window._scan_button.text() == "Cancel export"
    assert not export.isEnabled() and not button(window, "Move to Recycle Bin").isEnabled()
    assert not window._folder_picker.isEnabled()

    window._scan_button.click()  # cancel
    wait_for_export(qtbot, window)
    assert window.statusBar().currentMessage() == f"Export cancelled. Exported 0 photos to {tmp_path}."
    assert export.isEnabled() and button(window, "Move to Recycle Bin").isEnabled()


def test_an_export_that_cannot_start_shows_the_error(qtbot, window, monkeypatch, tmp_path):
    from dupimg.ui import export_worker

    scan_fake(qtbot, window, monkeypatch, two_pairs())
    answer_export(monkeypatch, WatermarkSettings(text="x"), tmp_path)
    errors = []
    monkeypatch.setattr(dialogs, "show_export_error", lambda _parent, message: errors.append(message))

    def refuse(*_args):
        raise PermissionError("denied")

    monkeypatch.setattr(export_worker, "export_watermarked", refuse)
    button(window, "Export with watermark…").click()
    wait_for_export(qtbot, window)
    assert errors == ["PermissionError: denied"]


def test_photos_that_fail_to_export_are_listed(qtbot, window, monkeypatch, tmp_path):
    scan_fake(qtbot, window, monkeypatch, two_pairs())  # files that do not exist on disk
    answer_export(monkeypatch, WatermarkSettings(text="x"), tmp_path)
    failures = []
    monkeypatch.setattr(dialogs, "show_failed_exports", lambda _parent, result: failures.append(result))
    button(window, "Export with watermark…").click()
    wait_for_export(qtbot, window)
    assert failures[0].failed == [(A, "file no longer exists"), (C, "file no longer exists")]
    assert window.statusBar().currentMessage() == f"Exported 0 photos to {tmp_path}."
