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
from dupimg.core.dedupe import actions
from dupimg.core.ai import models
from dupimg.core.ai.analysis import Analysis
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.pipeline import ScanCancelled, ScanResult
from dupimg.core.imaging.scanner import ImageFile
from dupimg.ui.common import dialogs
from dupimg.ui.dedupe import scan_settings
from dupimg.ui.dedupe import scan_worker as worker_module
from dupimg.ui.dedupe.image_card import THUMB_SIZE, ImageCard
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
    return window._duplicates._summary.findChild(QLabel).text()


def cards(window: MainWindow) -> dict[str, ImageCard]:
    return {card.path.name: card for card in window._duplicates._group_view._cards.values()}


def marked(window: MainWindow) -> set[str]:
    return {path.name for path in window._duplicates._session.marked}


def choose_folder(window: MainWindow, folder) -> None:
    window._duplicates._folder_picker.findChild(QListWidget).addItem(str(folder))


def wait_for_scan(qtbot, window: MainWindow) -> None:
    qtbot.waitUntil(lambda: window._duplicates._worker is None, timeout=20000)


def scan(qtbot, window: MainWindow, folder="photos") -> None:
    if not window._duplicates._folder_picker.folders():
        choose_folder(window, folder)
    window._duplicates._scan_button.click()
    wait_for_scan(qtbot, window)


def scan_fake(qtbot, window: MainWindow, monkeypatch, result: ScanResult) -> None:
    monkeypatch.setattr(worker_module, "run_scan", lambda *_args, **_kwargs: result)
    scan(qtbot, window)


def set_threshold(window: MainWindow, value: int) -> None:
    window._duplicates._settings._threshold._slider.setValue(value)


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
    assert window._duplicates._group_list.count() == count
    scan_fake(qtbot, window, monkeypatch, ScanResult(photos[:4]))
    assert window._duplicates._group_list.count() == 2


def test_cancelled_scan_keeps_the_last_review_and_frees_the_controls(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    slow = SlowScan()
    monkeypatch.setattr(worker_module, "run_scan", slow)
    window._duplicates._scan_button.click()
    assert slow.started.wait(5)
    qtbot.waitUntil(lambda: window.statusBar().currentMessage() == "Found 5 images…")
    assert window._duplicates._progress.isVisible() and not window._duplicates._folder_picker.isEnabled()
    assert not window._duplicates._settings._ai_box.isEnabled() and not window._duplicates._settings._threshold._slider.isEnabled()

    button(window, "Cancel").click()
    assert not window._duplicates._scan_button.isEnabled()  # cannot be cancelled twice
    wait_for_scan(qtbot, window)
    assert slow.cancelled and window.statusBar().currentMessage() == "Scan cancelled."
    assert window._duplicates._scan_button.text() == "Scan" and window._duplicates._scan_button.isEnabled()
    assert not window._duplicates._progress.isVisible() and window._duplicates._folder_picker.isEnabled()
    assert marked(window) == {"b.jpg", "d.jpg"}


def test_files_cannot_be_removed_while_a_new_scan_is_running(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    trash = button(window, "Move to Recycle Bin")
    assert trash.isEnabled()
    slow = SlowScan(two_pairs())
    monkeypatch.setattr(worker_module, "run_scan", slow)
    window._duplicates._scan_button.click()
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
    window._duplicates._scan_button.click()
    assert slow.started.wait(5)
    worker = window._duplicates._worker
    assert window.close()
    assert slow.cancelled and worker.isFinished()


def test_scan_without_a_folder_asks_for_one(qtbot, window, monkeypatch):
    scanned = []
    monkeypatch.setattr(worker_module, "run_scan", lambda folders, *_args, **_kwargs: scanned.append(folders) or ScanResult())
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: "")
    window._duplicates._scan_button.click()
    assert window._duplicates._worker is None and scanned == []

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: "C:/photos")
    window._duplicates._scan_button.click()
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
    window._duplicates._settings._ai_box.setChecked(True)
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
    window._duplicates._group_list.setCurrentRow(1)
    assert set(cards(window)) == {"c.jpg", "d.jpg"}
    cards(window)["d.jpg"]._toggle.click()
    assert marked(window) == {"b.jpg"} and totals(window).startswith("2 groups · 1 file marked")

    set_threshold(window, 2)
    assert set(cards(window)) == {"c.jpg", "d.jpg"} and marked(window) == {"b.jpg"}
    set_threshold(window, 16)  # both pairs join
    assert window._duplicates._group_list.count() == 1 and marked(window) == {"b.jpg", "c.jpg"}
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
    window._duplicates._group_list.setCurrentRow(-1)
    window._duplicates._group_view.remove_toggled.emit(A, True)
    window._duplicates._group_view.keep_all_requested.emit()
    assert marked(window) == {"b.jpg", "d.jpg"}


def test_settings_do_nothing_before_the_first_scan(window):
    set_threshold(window, 3)
    window._duplicates._settings._ai_box.setChecked(True)
    assert window._duplicates._settings._scene.isVisible()
    assert totals(window) == "" and window.statusBar().currentMessage() == ""


def test_ai_option_asks_for_a_new_scan_when_the_photos_were_not_analysed(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    window._duplicates._settings._ai_box.setChecked(True)
    assert "Press Scan again" in window.statusBar().currentMessage()
    assert totals(window).startswith("2 groups")


def test_ai_option_and_scene_slider_change_the_groups(qtbot, window, monkeypatch):
    result = ScanResult([photo(A, 4096, 0, 5.0), photo(B, 2048, 0xFFFF_FFFF, 6.0)], scene_pairs=[(A, B, 0.95)])
    monkeypatch.setattr(models, "missing", lambda: [])
    window._duplicates._settings._ai_box.setChecked(True)
    scan_fake(qtbot, window, monkeypatch, result)
    assert [group.kind for group in window._duplicates._session.groups] == ["scene"]
    assert window._duplicates._session.groups[0].keeper.file.path == B

    window._duplicates._settings._scene._slider.setValue(96)
    assert totals(window) == "No duplicate groups."
    window._duplicates._settings._scene._slider.setValue(90)
    assert totals(window).startswith("1 group")
    window._duplicates._settings._ai_box.setChecked(False)
    assert totals(window) == "No duplicate groups." and not window._duplicates._settings._scene.isVisible()


def test_burst_option_changes_the_groups_and_keeps_every_shot(qtbot, window, monkeypatch):
    result = ScanResult([photo(A, 4096, 0), photo(B, 2048, 0xFFFF_FFFF)], burst_pairs=[(A, B, 0.9)])
    scan_fake(qtbot, window, monkeypatch, result)
    assert [group.kind for group in window._duplicates._session.groups] == ["burst"]
    assert "burst" in window._duplicates._group_list.item(0).text() and marked(window) == set()

    window._duplicates._settings._bursts_box.setChecked(False)
    assert totals(window) == "No duplicate groups."
    window._duplicates._settings._bursts_box.setChecked(True)
    assert totals(window).startswith("1 group")


def test_compare_dialog_marks_files_like_the_cards_and_keeps_the_last_one(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    button(window, "Compare closely…").click()
    dialog = window._duplicates._compare
    assert set(dialog.panes) == {str(A), str(B)} and dialog.isModal()

    dialog.panes[str(B)].remove_box.click()  # unmark B
    assert marked(window) == {"d.jpg"} and not cards(window)["b.jpg"]._toggle.isChecked()
    dialog.panes[str(A)].remove_box.click()
    dialog.panes[str(B)].remove_box.click()  # would leave nothing in the group
    assert marked(window) == {"a.jpg", "d.jpg"}
    assert not dialog.panes[str(B)].remove_box.isChecked()
    assert "At least one file" in window.statusBar().currentMessage()

    dialog.reject()
    qtbot.waitUntil(lambda: window._duplicates._compare is None)


def test_closing_the_window_closes_the_compare_dialog(qtbot, window, monkeypatch):
    scan_fake(qtbot, window, monkeypatch, two_pairs())
    button(window, "Compare closely…").click()
    dialog = window._duplicates._compare
    window.close()
    assert not dialog.isVisible()


def blurry_scan(folder: Path) -> ScanResult:
    """Six sharp photos and two much softer ones, all different, taken within a minute."""
    images = []
    for index, sharpness in enumerate([100.0] * 6 + [20.0, 10.0]):
        path = folder / f"{index}.jpg"
        make_picture(index).save(path)
        stat = path.stat()
        found = Analysis(b"", sharpness, 0.0, 0.0, 5.0, 0, 0.0, float(index))
        images.append(HashedImage(ImageFile(path, stat.st_size, stat.st_mtime_ns), None, 0xFF << (8 * index), 100, 100, found))
    return ScanResult(images)


def test_blurry_photos_are_listed_unmarked_and_any_of_them_can_be_removed(qtbot, window, monkeypatch, tmp_path):
    sent = []
    monkeypatch.setattr(models, "missing", lambda: [])
    monkeypatch.setattr(actions, "send2trash", lambda path: sent.append(Path(path).name))
    monkeypatch.setattr(dialogs, "confirm_removal", lambda *_: True)
    window._duplicates._settings._ai_box.setChecked(True)
    set_threshold(window, 0)
    scan_fake(qtbot, window, monkeypatch, blurry_scan(tmp_path))

    assert window._duplicates._group_list.item(0).text().startswith("2 blurry photos")
    assert list(cards(window)) == ["7.jpg", "6.jpg"] and marked(window) == set()
    assert "suggested" not in " ".join(label.text() for label in cards(window)["7.jpg"].findChildren(QLabel))
    assert "10% as sharp" in " ".join(label.text() for label in cards(window)["7.jpg"].findChildren(QLabel))
    assert totals(window).startswith("0 groups · 2 blurry photos · 0 files marked")

    for card in cards(window).values():
        card._toggle.click()
    assert marked(window) == {"6.jpg", "7.jpg"}
    button(window, "Move to Recycle Bin").click()
    assert sorted(sent) == ["6.jpg", "7.jpg"]
    assert window._duplicates._group_list.count() == 0 and totals(window) == "No duplicate groups."


# --- removal ---------------------------------------------------------------


def test_declining_removal_changes_nothing(qtbot, window, library, monkeypatch):
    asked = []
    monkeypatch.setattr(dialogs, "confirm_removal", lambda _parent, count, size: asked.append((count, size)) and False)
    scan(qtbot, window, library["root"])
    expected = (4, sum(path.stat().st_size for path in window._duplicates._session.marked))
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
    expected = set(window._duplicates._session.marked) - {library["resized"]}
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


# --- watermark tab -----------------------------------------------------------


def test_the_window_has_a_duplicates_tab_and_a_watermark_tab(window):
    tabs = window._tabs
    assert [tabs.tabText(i) for i in range(tabs.count())] == ["Find duplicates", "Watermark"]
    assert tabs.currentIndex() == 0


def test_watermark_kept_photos_opens_them_in_the_watermark_tab(qtbot, window, library, monkeypatch):
    shortcut = button(window, "Watermark kept photos…")
    assert not shortcut.isEnabled()
    scan(qtbot, window, library["root"])
    cards(window)["copy.png"]._toggle.click()  # keep one of the suggested removals
    shortcut.click()
    assert window._tabs.currentWidget() is window._watermark
    kept = {image.file.path for image in window._duplicates._session.images} - window._duplicates._session.marked
    assert set(window._watermark.paths()) == kept
    assert library["copy"] in kept and library["resized"] not in kept

    # Scanning still works while the Watermark tab holds images.
    window._tabs.setCurrentIndex(0)
    scan(qtbot, window, library["root"])
    assert window.statusBar().currentMessage().startswith("Scanned 6 images")
    assert set(window._watermark.paths()) == kept


def test_watermark_tab_messages_go_to_the_status_bar(window):
    window._watermark.status.emit("hello")
    assert window.statusBar().currentMessage() == "hello"
