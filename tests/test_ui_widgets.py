"""Each widget on its own, with real Qt widgets and no display."""

import sys
import threading
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import shiboken6
from PIL import Image
from PySide6.QtCore import QObject, QPoint, QPointF, Qt, Signal
from PySide6.QtGui import QDesktopServices, QImage, QPixmap, QWheelEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QLabel, QListWidget, QMessageBox, QPushButton, QWidget

from conftest import make_picture
from dupimg.core.dedupe.actions import TrashResult
from dupimg.core.ai import models
from dupimg.core.ai.analysis import Analysis
from dupimg.core.dedupe.grouping import build_groups
from dupimg.core.imaging.hashing import HashedImage
from dupimg.core.dedupe.pipeline import ScanCancelled, ScanResult
from dupimg.core.dedupe.review import ReviewSession
from dupimg.core.imaging.scanner import ImageFile
from dupimg.core.watermark import presets as logo_presets
from dupimg.core.watermark.export import ExportResult
from dupimg.core.watermark.presets import presets, save_preset
from dupimg.core.watermark.settings import WatermarkSettings
from dupimg.ui.common import dialogs, thumbnails
from dupimg.ui.dedupe import image_card, scan_settings
from dupimg.ui.dedupe import scan_worker as worker_module
from dupimg.ui.dedupe.folder_picker import FolderPicker
from dupimg.ui.dedupe.group_list import GroupList
from dupimg.ui.dedupe.group_view import GroupView
from dupimg.ui.dedupe.image_card import THUMB_SIZE, ImageCard
from dupimg.ui.dedupe.scan_progress import ScanProgress
from dupimg.ui.common.widgets import LabeledSlider
from dupimg.ui.dedupe.scan_settings import ScanSettings
from dupimg.ui.dedupe.summary_bar import SummaryBar
from dupimg.ui.common.thumbnails import ThumbnailLoader
from dupimg.ui.watermark import tab as watermark_tab
from dupimg.ui.watermark.panel import WatermarkPanel
from dupimg.ui.watermark.tab import WatermarkTab
from dupimg.ui.dedupe.scan_worker import ScanWorker
from dupimg.util import human_size

pytestmark = pytest.mark.usefixtures("no_desktop")


def photo(path, phash=0, size=1000, sha=None, **fields) -> HashedImage:
    values = {"sharpness": 100.0, "highlights": 0.0, "shadows": 0.0, "aesthetic": 6.0, "faces": 0, "eyes_closed": 0.0}
    found = Analysis(b"", **{**values, **fields}, taken_at=0.0) if fields else None
    return HashedImage(ImageFile(Path(path), size, 0), sha, phash, 640, 480, found)


def button(widget: QWidget, text: str) -> QPushButton:
    return next(found for found in widget.findChildren(QPushButton) if found.text() == text)


def texts(widget: QWidget) -> str:
    return "\n".join(label.text() for label in widget.findChildren(QLabel))


class Thumbnails(QObject):
    """A loader that never finishes, and remembers what it was asked for."""

    loaded = Signal(str, int)

    def __init__(self):
        super().__init__()
        self.requested: list[str] = []

    def get(self, path, _size):
        self.requested.append(str(path))
        return None


# --- folders, settings, progress and totals --------------------------------


def test_folders_are_added_once_and_can_be_removed(qtbot, monkeypatch):
    picker = FolderPicker()
    qtbot.addWidget(picker)
    answers = iter(["C:/photos", "C:/photos", "", "C:/more"])  # the same folder twice, then cancelled
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: next(answers))
    for _ in range(4):
        button(picker, "Add folder…").click()
    assert picker.folders() == ["C:/photos", "C:/more"]

    button(picker, "Remove").click()  # nothing selected
    assert picker.folders() == ["C:/photos", "C:/more"]
    picker.findChild(QListWidget).setCurrentRow(0)
    button(picker, "Remove").click()
    assert picker.folders() == ["C:/more"]


def test_slider_label_follows_the_drag_but_the_value_waits_for_the_release(qtbot):
    slider = LabeledSlider((0, 16), 6, lambda value: f"Tolerance {value}", "help")
    qtbot.addWidget(slider)
    reported = []
    slider.value_changed.connect(lambda: reported.append(slider.value()))
    assert texts(slider) == "Tolerance 6" and reported == []

    slider._slider.setSliderDown(True)
    for position in (7, 8, 9):
        slider._slider.setSliderPosition(position)
    assert texts(slider) == "Tolerance 9" and reported == []
    slider._slider.setSliderDown(False)
    assert reported == [9]


def test_ai_can_only_be_switched_on_when_its_packages_are_installed(qtbot, monkeypatch):
    for installed in (False, True):
        monkeypatch.setattr(scan_settings.ai, "installed", lambda installed=installed: installed)
        settings = ScanSettings()
        qtbot.addWidget(settings)
        assert settings._ai_box.isEnabled() is installed
        assert ("uv sync --extra ai" in settings._ai_box.toolTip()) is not installed
        settings.set_scanning(True)
        assert not settings._ai_box.isEnabled()
        settings.set_scanning(False)  # the end of a scan must not enable a missing feature
        assert settings._ai_box.isEnabled() is installed


def test_the_exe_says_ai_is_not_included_instead_of_how_to_install_it(qtbot, monkeypatch):
    monkeypatch.setattr(scan_settings.ai, "installed", lambda: False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)  # set by PyInstaller
    settings = ScanSettings()
    qtbot.addWidget(settings)
    assert not settings._ai_box.isEnabled() and "Not included in the .exe" in settings._ai_box.toolTip()


def test_progress_shows_downloads_larger_than_a_32_bit_number(qtbot):
    progress = ScanProgress()
    qtbot.addWidget(progress)
    progress.show_progress("downloading", 3 * 2**30, 4 * 2**30)
    assert progress.value() / progress.maximum() == 0.75
    assert progress.format() == "Downloading AI models 3.0 GB / 4.0 GB"
    progress.show_progress("downloading", 0, 0)
    assert progress.value() == 0


def test_progress_counts_files_and_is_busy_while_the_total_is_unknown(qtbot):
    progress = ScanProgress()
    qtbot.addWidget(progress)
    progress.show_progress("hashing", 3, 10)
    assert (progress.value(), progress.maximum(), progress.format()) == (3, 10, "Hashing 3 / 10")
    progress.show_progress("scanning", 200, 0)
    assert (progress.minimum(), progress.maximum()) == (0, 0)


@pytest.mark.parametrize(
    ("size", "text"), [(0, "0 B"), (1023, "1023 B"), (1024, "1.0 KB"), (5 * 2**20, "5.0 MB"), (3 * 2**40, "3072.0 GB")]
)
def test_file_sizes_use_the_largest_fitting_unit_up_to_gigabytes(size, text):
    assert human_size(size) == text


def test_summary_shows_totals_and_blocks_removal_when_nothing_can_be_removed(qtbot):
    bar, session = SummaryBar(), ReviewSession()
    qtbot.addWidget(bar)
    trash = button(bar, "Move to Recycle Bin")
    export = button(bar, "Watermark kept photos…")
    bar.show_totals(session, can_remove=True)
    assert texts(bar) == "" and not trash.isEnabled() and not export.isEnabled()

    session.load(ScanResult([photo("a.jpg", phash=0), photo("b.jpg", phash=2**40 - 1)]))
    session.regroup(0, False, 0.9)
    bar.show_totals(session, can_remove=True)
    assert texts(bar) == "No duplicate groups." and not trash.isEnabled() and export.isEnabled()
    bar.show_totals(session, can_remove=False)
    assert not export.isEnabled()

    session.load(ScanResult([photo("a.jpg", size=4096), photo("b.jpg", size=2048)]))
    session.regroup(0, False, 0.9)
    bar.show_totals(session, can_remove=True)
    assert texts(bar) == "1 group · 1 file marked for removal (2.0 KB)" and trash.isEnabled()
    bar.show_totals(session, can_remove=False)
    assert not trash.isEnabled()


def test_skipped_button_is_hidden_again_when_no_file_was_skipped(qtbot):
    bar = SummaryBar()
    qtbot.addWidget(bar)
    bar.show_skipped_count(2)
    assert not button(bar, "2 files skipped").isHidden()
    bar.show_skipped_count(0)
    assert bar._skipped_button.isHidden()


# --- dialogs ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("answer", "confirmed"), [(QMessageBox.StandardButton.Yes, True), (QMessageBox.StandardButton.Cancel, False)]
)
def test_removal_states_what_will_happen_and_defaults_to_cancel(qtbot, monkeypatch, answer, confirmed):
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args) or answer)
    assert dialogs.confirm_removal(None, 3, 2048) is confirmed
    _parent, _title, text, _buttons, default = asked[0]
    assert "3 files (2.0 KB)" in text and "Recycle Bin" in text
    assert default == QMessageBox.StandardButton.Cancel


@pytest.mark.parametrize(
    ("answer", "confirmed"), [(QMessageBox.StandardButton.Ok, True), (QMessageBox.StandardButton.Cancel, False)]
)
def test_model_download_states_its_size_and_folder(qtbot, monkeypatch, answer, confirmed):
    asked = []
    monkeypatch.setattr(QMessageBox, "question", lambda *args: asked.append(args[2]) or answer)
    wanted = [models.Model("a", "", "", 1024), models.Model("b", "", "", 2048)]
    assert dialogs.confirm_model_download(None, wanted) is confirmed
    assert "3.0 KB" in asked[0] and str(models.models_dir()) in asked[0]


def test_file_problems_are_listed_with_their_reasons(qtbot, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: shown.append((box.text(), box.detailedText())))
    dialogs.show_skipped(None, [(Path("bad.jpg"), "cannot decode")])
    dialogs.show_failed_removals(None, TrashResult([Path("gone.jpg")], [(Path("busy.jpg"), "in use")]))
    (skipped, skipped_details), (failed, failed_details) = shown
    assert skipped.startswith("1 file could not be read") and skipped_details == "bad.jpg\n    cannot decode"
    assert "1 files were moved" in failed and "1 files were left" in failed
    assert failed_details == "busy.jpg\n    in use"


def test_failed_exports_are_listed_with_their_reasons(qtbot, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: shown.append((box.text(), box.detailedText())))
    dialogs.show_failed_exports(None, ExportResult([(Path("a.jpg"), Path("out/a.jpg"))], [(Path("b.jpg"), "bad")]))
    assert shown == [("1 image exported.\n1 image could not be exported.", "b.jpg\n    bad")]


def test_export_error_shows_its_message(qtbot, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: shown.append(args[1:]))
    dialogs.show_export_error(None, "PermissionError: denied")
    assert shown == [("Export failed", "PermissionError: denied")]


def test_scan_error_shows_its_message(qtbot, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *args: shown.append(args[2]))
    dialogs.show_scan_error(None, "OSError: disk removed")
    assert shown == ["OSError: disk removed"]


# --- one image -------------------------------------------------------------


def test_card_shows_the_file_and_reports_the_choice(qtbot):
    card = ImageCard(photo("C:/my photos/a.arw", size=2048), suggested=True, removed=False, verdict="AI score 5.0")
    qtbot.addWidget(card)
    shown = texts(card)
    assert "a.arw  ★ suggested" in shown and "640 × 480 · 2.0 KB · ARW" in shown and "AI score 5.0" in shown
    with qtbot.waitSignal(card.remove_toggled) as toggled:
        button(card, "Keep").click()
    assert toggled.args == [Path("C:/my photos/a.arw"), True]
    card.set_removed(True)
    assert button(card, "Remove").isChecked()


def test_double_click_opens_the_file(qtbot, monkeypatch, tmp_path):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(Path(url.toLocalFile())))
    card = ImageCard(photo(tmp_path / "ảnh #1.jpg"), suggested=False, removed=True)
    qtbot.addWidget(card)
    assert "suggested" not in texts(card)
    qtbot.mouseDClick(card.thumbnail, Qt.MouseButton.LeftButton)
    assert opened == [tmp_path / "ảnh #1.jpg"]


def test_show_in_folder_selects_the_file_on_windows_and_opens_its_folder_elsewhere(qtbot, monkeypatch, tmp_path):
    started, opened = [], []
    monkeypatch.setattr(image_card, "subprocess", SimpleNamespace(Popen=started.append))
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(Path(url.toLocalFile())))
    path = tmp_path / "my photo, 1.jpg"
    card = ImageCard(photo(path), suggested=False, removed=False)
    qtbot.addWidget(card)

    monkeypatch.setattr(image_card, "sys", SimpleNamespace(platform="win32"))
    button(card, "Show in folder").click()
    assert started == [f'explorer /select,"{path}"'] and opened == []  # quoted: Explorer splits on spaces and commas

    monkeypatch.setattr(image_card, "sys", SimpleNamespace(platform="linux"))
    button(card, "Show in folder").click()
    assert len(started) == 1 and opened == [tmp_path]


# --- one group -------------------------------------------------------------


@pytest.fixture
def view(qtbot):
    widget = GroupView(Thumbnails())
    qtbot.addWidget(widget)
    widget.resize(600, 800)
    widget.show()
    return widget


def group_of(*photos, **options):
    (group,) = build_groups(photos, **options)
    return group


@pytest.mark.parametrize(
    ("group", "title"),
    [
        (group_of(photo("a", sha="x"), photo("b", sha="x")), "2 byte-identical files"),
        (group_of(photo("a"), photo("b", phash=0b111)), "2 similar images (up to 3 of 64 hash bits differ)"),
        (
            group_of(photo("a"), photo("b", phash=0xFFFF_FFFF), scene_pairs=[(Path("a"), Path("b"), 0.99)]),
            "2 photos of the same scene, taken moments apart (matched by AI)",
        ),
        (
            group_of(photo("a"), photo("b", phash=0xFFFF_FFFF), burst_pairs=[(Path("a"), Path("b"), 0.9)]),
            "2 shots of the same view, taken seconds apart",
        ),
    ],
    ids=["exact", "similar", "scene", "burst"],
)
def test_group_title_says_why_the_files_match(view, group, title):
    view.show_group(group, ())
    assert view._title.text() == title


def test_group_shows_marks_and_only_the_best_file_as_suggested(view):
    group = group_of(photo("a.jpg", size=3), photo("b.jpg", size=2), photo("c.jpg", size=1))
    view.show_group(group, {Path("c.jpg")})
    cards = {card.path.name: card for card in view.findChildren(ImageCard)}
    assert [name for name, card in cards.items() if "suggested" in texts(card)] == ["a.jpg"]
    assert [name for name, card in cards.items() if card._toggle.isChecked()] == ["c.jpg"]
    view.set_removed(Path("b.jpg"), True)
    view.set_removed(Path("not shown.jpg"), True)  # a file from another group
    assert [name for name, card in cards.items() if card._toggle.isChecked()] == ["b.jpg", "c.jpg"]

    view.show_group(None, ())
    assert "Add folders and press Scan" in texts(view) and view._keep_all.isHidden()


def test_ai_feedback_is_shown_only_when_every_photo_was_analysed(view):
    view.show_group(group_of(photo("a.jpg", sharpness=100.0), photo("b.jpg", sharpness=10.0)), ())
    cards = {card.path.name: texts(card) for card in view.findChildren(ImageCard)}
    assert "AI score 6.0" in cards["a.jpg"] and "blurry" not in cards["a.jpg"]
    assert "· blurry" in cards["b.jpg"]
    view.show_group(group_of(photo("c.jpg", sharpness=100.0), photo("d.jpg")), ())
    assert "AI score" not in "".join(texts(card) for card in view._cards.values())


@pytest.mark.parametrize(
    ("height", "modifier", "moves"),
    [
        (800, Qt.KeyboardModifier.NoModifier, "sideways"),  # nothing to scroll vertically
        (250, Qt.KeyboardModifier.NoModifier, "down"),
        (250, Qt.KeyboardModifier.ShiftModifier, "sideways"),
    ],
)
def test_mouse_wheel_scrolls_the_way_that_is_useful(qtbot, view, height, modifier, moves):
    view.resize(600, height)
    view.show_group(group_of(*(photo(f"{index}.jpg") for index in range(8))), ())
    area = view._scroll
    sideways, down = area.horizontalScrollBar(), area.verticalScrollBar()
    qtbot.waitUntil(lambda: sideways.maximum() > 0 and (down.maximum() > 0) == (height == 250))
    event = QWheelEvent(
        QPointF(50, 50), QPointF(50, 50), QPoint(), QPoint(0, -120), Qt.MouseButton.NoButton, modifier,
        Qt.ScrollPhase.NoScrollPhase, False,
    )  # fmt: skip
    QApplication.sendEvent(area.viewport(), event)
    assert (sideways.value() > 0, down.value() > 0) == (moves == "sideways", moves == "down")


def test_cards_show_their_thumbnail_or_that_there_is_none(qtbot, library):
    loader = ThumbnailLoader()
    widget = GroupView(loader)
    qtbot.addWidget(widget)
    widget.show_group(group_of(photo(library["base"]), photo(library["broken"])), ())
    good, broken = widget._cards[str(library["base"])], widget._cards[str(library["broken"])]
    assert good.thumbnail.text() == "Loading…"
    qtbot.waitUntil(lambda: not good.thumbnail.pixmap().isNull() and broken.thumbnail.text() == "No preview")
    assert good.thumbnail.pixmap().width() == THUMB_SIZE

    widget.show_group(None, ())
    loader.loaded.emit(str(library["base"]), THUMB_SIZE)  # finished after the user moved on
    assert "Add folders" in texts(widget)
    loader.shutdown()


# --- group list ------------------------------------------------------------


def many_groups(count: int):
    photos = [photo(f"{index}-{copy}.jpg", phash=index, size=2048) for index in range(count) for copy in "ab"]
    return build_groups(photos, threshold=0)


def test_list_loads_icons_only_for_visible_rows(qtbot):
    loader = Thumbnails()
    widget = GroupList(loader)
    qtbot.addWidget(widget)
    widget.resize(300, 400)
    widget.show()
    groups = many_groups(100)
    widget.set_groups(groups)
    first, last = str(groups[0].keeper.file.path), str(groups[-1].keeper.file.path)
    qtbot.waitUntil(lambda: first in loader.requested)
    assert last not in loader.requested and len(set(loader.requested)) < 20
    widget.scrollToBottom()
    qtbot.waitUntil(lambda: last in loader.requested)
    assert str(groups[50].keeper.file.path) not in loader.requested


def test_list_describes_groups_and_shows_their_icons(qtbot, library):
    loader = ThumbnailLoader()
    widget = GroupList(loader)
    qtbot.addWidget(widget)
    widget.resize(300, 400)
    widget.show()
    widget.set_groups([group_of(photo(library["base"], sha="x", size=2048), photo(library["copy"], sha="x", size=2048))])
    assert widget.item(0).text() == "2 files · exact copies\n2.0 KB reclaimable"
    qtbot.waitUntil(lambda: not widget.item(0).icon().isNull())
    loader.loaded.emit("no longer listed.jpg", 56)
    loader.shutdown()


def test_list_can_be_refilled_and_emptied_while_it_is_resized(qtbot):
    widget = GroupList(Thumbnails())
    qtbot.addWidget(widget)
    widget.resize(300, 200)
    widget.show()
    for count in (30, 3, 0, 50):  # adding rows shows a scrollbar, which resizes the list part-way through
        widget.set_groups(many_groups(count))
        widget.resize(300, 150 + count)
        QApplication.processEvents()
        assert widget.count() == count


# --- thumbnails ------------------------------------------------------------


@pytest.fixture
def loader(qtbot):
    made = ThumbnailLoader()
    yield made
    made.shutdown()


def load(qtbot, loader: ThumbnailLoader, path, size: int) -> QPixmap:
    with qtbot.waitSignal(loader.loaded, check_params_cb=lambda *args: args == (str(path), size)):
        assert loader.get(path, size) is None
    return loader.get(path, size)


def solid(colour: str) -> QImage:
    image = QImage(4, 4, QImage.Format.Format_RGB32)
    image.fill(Qt.GlobalColor.red if colour == "red" else Qt.GlobalColor.blue)
    return image


def colour(pixmap: QPixmap) -> str:
    return "red" if pixmap.toImage().pixelColor(1, 1).red() else "blue"


def test_thumbnail_is_upright_and_fits_the_size(qtbot, loader, library):
    pixmap = load(qtbot, loader, library["rotated"], 100)
    assert (pixmap.width(), pixmap.height()) == (100, 75)  # stored sideways, as 480 x 640


def test_thumbnail_keeps_its_colours(qtbot, loader, tmp_path):
    Image.new("RGB", (50, 50), (250, 10, 20)).save(tmp_path / "red.png")
    assert load(qtbot, loader, tmp_path / "red.png", 20).toImage().pixelColor(5, 5).getRgb() == (250, 10, 20, 255)


def test_unreadable_thumbnail_is_null_and_not_tried_again(qtbot, loader, library, monkeypatch):
    assert load(qtbot, loader, library["broken"], 50).isNull()
    monkeypatch.setattr(thumbnails, "load_thumbnail", lambda *_: pytest.fail("decoded twice"))
    assert loader.get(library["broken"], 50).isNull()


def test_a_thumbnail_requested_twice_is_decoded_once(qtbot, loader, monkeypatch):
    release, decoded = threading.Event(), []

    def decode(path, _size):
        decoded.append(path)
        assert release.wait(5)
        return solid("red")

    monkeypatch.setattr(thumbnails, "load_thumbnail", decode)
    with qtbot.waitSignal(loader.loaded):
        assert loader.get("a.jpg", 50) is None
        assert loader.get("a.jpg", 50) is None
        release.set()
    assert decoded == ["a.jpg"]


def test_full_cache_drops_the_thumbnail_unused_for_longest(qtbot, loader, monkeypatch):
    monkeypatch.setattr(thumbnails, "_CACHE_LIMIT", 2)
    monkeypatch.setattr(thumbnails, "load_thumbnail", lambda *_: solid("red"))
    load(qtbot, loader, "a.jpg", 50)
    load(qtbot, loader, "b.jpg", 50)
    assert loader.get("a.jpg", 50)  # now "b" is the oldest
    load(qtbot, loader, "c.jpg", 50)
    assert loader.get("a.jpg", 50) and loader.get("c.jpg", 50)
    load(qtbot, loader, "b.jpg", 50)  # had to be decoded again


def test_forgotten_files_are_decoded_again_at_every_size(qtbot, loader, monkeypatch):
    monkeypatch.setattr(thumbnails, "load_thumbnail", lambda *_: solid("red"))
    for path, size in (("a.jpg", 50), ("a.jpg", 60), ("b.jpg", 50)):
        load(qtbot, loader, path, size)
    loader.forget([Path("a.jpg")])
    assert loader.get("b.jpg", 50)
    load(qtbot, loader, "a.jpg", 50)
    load(qtbot, loader, "a.jpg", 60)


def test_thumbnail_started_before_a_clear_never_replaces_the_new_one(qtbot, loader, monkeypatch):
    old_started, release_old, old_finished = threading.Event(), threading.Event(), threading.Event()

    def decode(_path, _size):
        if not old_started.is_set():
            old_started.set()
            assert release_old.wait(5)
            old_finished.set()
            return solid("red")
        return solid("blue")

    monkeypatch.setattr(thumbnails, "load_thumbnail", decode)
    assert loader.get("a.jpg", 50) is None
    assert old_started.wait(5)
    loader.clear()
    assert colour(load(qtbot, loader, "a.jpg", 50)) == "blue"

    release_old.set()
    assert old_finished.wait(5)
    loader._pool.waitForDone()
    QApplication.processEvents()  # deliver the old result
    assert colour(loader.get("a.jpg", 50)) == "blue"


def test_decoding_can_finish_after_the_window_is_gone(qtbot, loader, library, monkeypatch):
    started, release, errors = threading.Event(), threading.Event(), []
    monkeypatch.setattr(threading, "excepthook", errors.append)

    def decode(_path, _size):
        started.set()
        assert release.wait(5)
        return solid("red")

    monkeypatch.setattr(thumbnails, "load_thumbnail", decode)
    loader.get("a.jpg", 50)
    assert started.wait(5)
    shiboken6.delete(loader._signals)
    release.set()
    assert loader._pool.waitForDone(5000) and errors == []


# --- scan worker -----------------------------------------------------------


def test_worker_limits_progress_updates_but_always_sends_the_last(qtbot, monkeypatch):
    def scan(_folders, _cache, report, _cancel, analyze):
        for done in (1, 2, 3, 10):
            report("hashing", done, 10)
        return ScanResult()

    monkeypatch.setattr(worker_module, "run_scan", scan)
    monkeypatch.setattr(worker_module, "time", SimpleNamespace(monotonic=lambda: 100.0))  # all at the same moment
    worker, received = ScanWorker(["photos"]), []
    worker.progress.connect(lambda *event: received.append(event))
    worker.run()
    assert received == [("hashing", 1, 10), ("hashing", 10, 10)]


@pytest.mark.parametrize(
    ("outcome", "expected"),
    [
        (ScanResult(), "done"),
        (ScanCancelled(), "cancelled"),
        (PermissionError("no access"), "PermissionError: no access"),
    ],
)
def test_worker_reports_exactly_one_outcome(qtbot, monkeypatch, outcome, expected):
    def scan(*_args, **_kwargs):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(worker_module, "run_scan", scan)
    worker, received = ScanWorker(["photos"]), []
    worker.done.connect(lambda _result: received.append("done"))
    worker.cancelled.connect(lambda: received.append("cancelled"))
    worker.failed.connect(received.append)
    worker.run()
    assert received == [expected]


def test_worker_scans_real_files(qtbot, library):
    make_picture(5).save(library["root"] / "new.png")
    worker = ScanWorker([str(library["root"])])
    with qtbot.waitSignal(worker.done, timeout=20000) as done:
        worker.start()
    assert worker.wait(5000)
    assert len(done.args[0].images) == 7


# --- watermark settings ------------------------------------------------------


def panel(qtbot, settings=WatermarkSettings()) -> WatermarkPanel:
    made = WatermarkPanel(settings)
    qtbot.addWidget(made)
    return made


def test_watermark_panel_shows_and_returns_the_settings(qtbot):
    chosen = WatermarkSettings(
        use_logo=True, logo_path="", logo_scale=0.3, logo_opacity=0.6, logo_anchor="top-left", logo_margin=0.05,
        use_text=False, text="hi", text_size=0.05, text_color="#123456", text_opacity=0.9,
        text_anchor="bottom-center", text_margin=0.01, jpeg_quality=80,
    )  # fmt: skip
    shown = panel(qtbot, chosen)
    assert shown.settings() == replace(chosen, logo_path=None)


def test_each_mark_has_its_own_position_opacity_and_margin(qtbot):
    shown = panel(qtbot, WatermarkSettings(use_logo=True))
    with qtbot.waitSignal(shown.changed):
        shown._logo_anchor.button("top-left").click()
    shown._text_anchor.button("middle-center").click()
    shown._logo_opacity._slider.setValue(40)
    shown._text_opacity._slider.setValue(90)
    shown._logo_margin._slider.setValue(5)
    shown._text_margin._slider.setValue(0)
    settings = shown.settings()
    assert (settings.logo_anchor, settings.text_anchor) == ("top-left", "middle-center")
    assert (settings.logo_opacity, settings.text_opacity) == (0.4, 0.9)
    assert (settings.logo_margin, settings.text_margin) == (0.05, 0.0)


def test_ticking_the_sections_chooses_what_is_drawn(qtbot, tmp_path):
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (10, 10), "red").save(logo)
    shown = panel(qtbot, WatermarkSettings(logo_path=str(logo)))
    assert shown.problem() == "Type the watermark text."  # text is ticked by default
    shown._text_edit.setText("hi")
    assert shown.problem() == ""
    with qtbot.waitSignal(shown.changed):
        shown._text_box.setChecked(False)
    assert shown.problem() == "Tick Logo watermark or Text watermark."
    shown._logo_box.setChecked(True)
    assert shown.problem() == "" and shown.settings().use_logo and not shown.settings().use_text
    assert not shown._text_edit.isEnabled()  # an unticked section is greyed out


def test_unticking_a_mark_removes_it_from_the_preview(qtbot, library):
    shown = panel(qtbot, WatermarkSettings(text="HELLO"))
    shown.set_preview(library["base"])
    marked = shown._preview.pixmap().toImage()
    shown._text_box.setChecked(False)
    assert shown._preview.pixmap().toImage() != marked


def test_watermark_preview_follows_the_settings_and_the_photo(qtbot, library):
    shown = panel(qtbot)
    assert shown._preview.text() == "No preview"
    shown.set_preview(library["base"])
    blank = shown._preview.pixmap().toImage()
    shown._text_edit.setText("HELLO")
    marked = shown._preview.pixmap().toImage()
    assert marked != blank
    shown._text_anchor.button("top-left").click()
    assert shown._preview.pixmap().toImage() != marked
    shown.set_preview(library["broken"])
    assert shown._preview.text() == "No preview"


def test_watermark_panel_picks_and_clears_a_logo(qtbot, monkeypatch, tmp_path):
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (10, 10), "red").save(logo)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_args: (str(logo), ""))
    shown = panel(qtbot, WatermarkSettings(use_logo=True, use_text=False))
    assert shown.problem() == "Choose a logo file."
    button(shown, "Choose logo…").click()
    assert shown.settings().logo_path == str(logo) and shown.problem() == ""
    button(shown, "Clear").click()
    assert shown.settings().logo_path is None and shown.problem() == "Choose a logo file."

    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_args: ("", ""))
    button(shown, "Choose logo…").click()  # cancelled: nothing changes
    assert shown.settings().logo_path is None


def test_watermark_panel_reports_an_unreadable_logo(qtbot, tmp_path):
    (tmp_path / "logo.png").write_bytes(b"not a png")
    shown = panel(qtbot, WatermarkSettings(use_logo=True, logo_path=str(tmp_path / "logo.png"), text="x"))
    assert shown.problem().startswith("The logo can't be read")
    shown._logo_box.setChecked(False)  # an unticked logo does not matter
    assert shown.problem() == ""


def pick_logo(shown: WatermarkPanel, name: str) -> None:
    """Choose a logo in the drop-down, by the name it shows."""
    shown._logo_picker.setCurrentIndex(shown._logo_picker.findText(name))


def logo_names(shown: WatermarkPanel) -> list[str]:
    return [shown._logo_picker.itemText(index) for index in range(shown._logo_picker.count())]


def preset_buttons(shown: WatermarkPanel) -> tuple[bool, bool]:
    """Whether the logo can be saved as a preset, and removed from the presets."""
    return button(shown, "Save as preset").isEnabled(), button(shown, "Remove preset").isEnabled()


def test_picking_a_logo_preset_changes_only_the_logo(qtbot, library):
    before = WatermarkSettings(
        use_logo=True, logo_scale=0.4, logo_opacity=0.6, logo_anchor="top-left", logo_margin=0.05, use_text=False
    )
    shown = panel(qtbot, before)
    shown.set_preview(library["base"])
    blank = shown._preview.pixmap().toImage()
    assert shown.problem() == "Choose a logo file." and preset_buttons(shown) == (False, False)
    with qtbot.waitSignal(shown.changed):
        pick_logo(shown, "Logo HT")
    assert shown.settings() == replace(before, logo_path="builtin:Logo HT.png")
    assert shown.problem() == "" and shown._preview.pixmap().toImage() != blank
    assert preset_buttons(shown) == (False, False)  # it comes with the app

    again = panel(qtbot, shown.settings())  # as after a restart
    assert again._logo_picker.currentText() == "Logo HT" and again.problem() == ""


def test_a_chosen_logo_can_be_saved_as_a_preset_and_removed(qtbot, monkeypatch, tmp_path):
    logo = tmp_path / "Youth.png"
    Image.new("RGBA", (10, 10), "red").save(logo)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_args: (logo.as_posix(), ""))
    shown = panel(qtbot, WatermarkSettings(use_logo=True, use_text=False))
    button(shown, "Choose logo…").click()
    assert logo_names(shown)[-1] == "Youth.png" and preset_buttons(shown) == (True, False)

    button(shown, "Save as preset").click()
    saved = presets()[-1]
    assert shown.settings().logo_path == saved.logo_path != str(logo)
    assert logo_names(shown) == [preset.name for preset in presets()] and "Youth" in logo_names(shown)
    assert preset_buttons(shown) == (False, True)

    monkeypatch.setattr(logo_presets, "send2trash", lambda path: Path(path).unlink())
    button(shown, "Remove preset").click()
    assert shown.settings().logo_path is None and shown.problem() == "Choose a logo file."
    assert "Youth" not in logo_names(shown) and preset_buttons(shown) == (False, False)
    assert logo.exists()


def test_the_logo_dialog_opens_at_the_chosen_file_but_not_in_the_presets_folder(qtbot, monkeypatch, tmp_path):
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (10, 10), "red").save(logo)
    starts = []
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", lambda _parent, _title, start, _filter: starts.append(start) or ("", "")
    )
    shown = panel(qtbot, WatermarkSettings(use_logo=True, logo_path=str(logo)))
    assert shown._logo_picker.currentText() == "logo.png"  # a remembered file that is not a preset
    button(shown, "Choose logo…").click()
    pick_logo(shown, "Logo HT")
    button(shown, "Choose logo…").click()
    assert starts == [str(logo), ""]


def test_a_preset_that_cannot_be_saved_or_removed_is_reported(qtbot, monkeypatch, tmp_path):
    shown_errors = []
    monkeypatch.setattr(QMessageBox, "critical", lambda _parent, _title, text: shown_errors.append(text))
    logo = tmp_path / "logo.png"
    Image.new("RGBA", (10, 10), "red").save(logo)
    shown = panel(qtbot, WatermarkSettings(use_logo=True, logo_path=str(logo)))
    logo.unlink()
    button(shown, "Save as preset").click()
    assert "could not be saved" in shown_errors.pop() and shown.settings().logo_path == str(logo)

    Image.new("RGBA", (10, 10), "red").save(logo)
    saved = save_preset(logo)
    shown = panel(qtbot, WatermarkSettings(use_logo=True, logo_path=saved.logo_path))
    monkeypatch.setattr(logo_presets, "send2trash", lambda _path: (_ for _ in ()).throw(OSError("in use")))
    button(shown, "Remove preset").click()
    assert "in use" in shown_errors.pop() and shown.settings().logo_path == saved.logo_path


def test_opening_the_logo_list_shows_icons_even_with_an_unreadable_preset(qtbot):
    logo_presets.presets_dir().mkdir(parents=True)
    (logo_presets.presets_dir() / "broken.png").write_bytes(b"not a png")
    shown = panel(qtbot, WatermarkSettings(use_logo=True))
    shown.show()
    picker = shown._logo_picker
    picker.showPopup()
    picker.hidePopup()
    icons = {picker.itemText(index): not picker.itemIcon(index).isNull() for index in range(picker.count())}
    assert icons["Logo HT"] and not icons["broken"]


def test_the_mouse_wheel_does_not_change_the_logo(qtbot, tmp_path):
    Image.new("RGBA", (10, 10), "red").save(tmp_path / "other.png")
    save_preset(tmp_path / "other.png")  # a second logo the wheel could move to
    shown = panel(qtbot, WatermarkSettings(use_logo=True, logo_path="builtin:Logo HT.png"))
    shown.show()
    down = QWheelEvent(
        QPointF(5, 5), QPointF(5, 5), QPoint(0, 0), QPoint(0, -120),
        Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False,
    )  # fmt: skip
    QApplication.sendEvent(shown._logo_picker, down)
    assert shown.settings().logo_path == "builtin:Logo HT.png"


def test_watermark_panel_picks_a_colour(qtbot, monkeypatch):
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QColorDialog

    shown = panel(qtbot)
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_args: QColor("#ff8800"))
    shown._color_button.click()
    assert shown.settings().text_color == "#ff8800"
    monkeypatch.setattr(QColorDialog, "getColor", lambda *_args: QColor())  # cancelled
    shown._color_button.click()
    assert shown.settings().text_color == "#ff8800"


# --- watermark tab -----------------------------------------------------------


@pytest.fixture
def tab(qtbot):
    made = WatermarkTab(Thumbnails())
    qtbot.addWidget(made)
    made.show()
    yield made
    made.shutdown()


def names(tab: WatermarkTab) -> list[str]:
    return [path.name for path in tab.paths()]


def ready_to_export(tab: WatermarkTab, out_dir: Path) -> None:
    tab._panel._text_edit.setText("© me")
    tab._out_edit.setText(str(out_dir))


def wait_for_export(qtbot, tab: WatermarkTab) -> None:
    qtbot.waitUntil(lambda: tab._worker is None, timeout=20000)


def test_images_and_folders_are_added_once_and_the_first_is_previewed(qtbot, tab, library, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *_args: ([str(library["base"]), str(library["text"])], ""))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: str(library["root"] / "sub"))
    statuses = []
    tab.status.connect(statuses.append)

    button(tab, "Add images…").click()
    assert names(tab) == ["base.png"] and tab._count.text() == "1 image"
    assert statuses == ["Ignored 1 file that could not be read or are not images."]
    assert tab._panel._photo is not None  # the first image is selected and previewed

    button(tab, "Add folder…").click()
    button(tab, "Add folder…").click()  # the same folder again adds nothing
    assert names(tab) == ["base.png", "copy.png", "rotated.jpg"]

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *_args: ([], ""))
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: "")
    button(tab, "Add images…").click()
    button(tab, "Add folder…").click()
    assert len(tab.paths()) == 3


def test_dropped_files_and_folders_are_added(qtbot, tab, library):
    from PySide6.QtCore import QMimeData, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDropEvent

    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(library["other"])), QUrl.fromLocalFile(str(library["root"] / "sub"))])
    position = QPoint(10, 10)
    enter = QDragEnterEvent(position, Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    tab.dragEnterEvent(enter)
    assert enter.isAccepted()
    tab.dropEvent(QDropEvent(QPointF(position), Qt.DropAction.CopyAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
    assert names(tab) == ["other.png", "copy.png", "rotated.jpg"]

    web = QMimeData()
    web.setUrls([QUrl("https://example.com/a.jpg")])
    enter = QDragEnterEvent(position, Qt.DropAction.CopyAction, web, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    enter.ignore()
    tab.dragEnterEvent(enter)
    assert not enter.isAccepted()


def test_images_can_be_removed_and_cleared(qtbot, tab, library):
    tab.set_images([library["base"], library["other"], library["resized"]])
    tab._list.clearSelection()
    assert not tab._remove_button.isEnabled()
    tab._list.setCurrentRow(1)
    button(tab, "Remove").click()
    assert names(tab) == ["base.png", "resized.png"]
    tab.set_images([library["copy"]])  # replaces the list
    assert names(tab) == ["copy.png"]
    button(tab, "Clear").click()
    assert tab.paths() == [] and tab._count.text() == "" and not tab._clear_button.isEnabled()


def test_selecting_an_image_previews_it(qtbot, tab, library):
    tab.set_images([library["base"], library["other"]])
    first = tab._panel._photo
    tab._list.setCurrentRow(1)
    assert tab._panel._photo is not first and tab._panel._photo is not None


def test_the_list_shows_thumbnails_for_the_rows_on_screen(qtbot, tab, library):
    loader = tab._list._loader
    tab.set_images([library["base"], library["other"]])
    qtbot.waitUntil(lambda: len(loader.requested) >= 2)
    pixmap = QPixmap(10, 10)
    loader.get = lambda _path, _size: pixmap
    loader.loaded.emit(str(library["other"]), watermark_tab._ICON)
    loader.loaded.emit(str(library["other"]), 999)  # another size: ignored
    loader.loaded.emit("unknown.jpg", watermark_tab._ICON)
    assert not tab._list.item(1).icon().isNull()


def test_export_needs_images_a_mark_and_a_folder(qtbot, tab, library, tmp_path):
    export = tab._export_button
    assert not export.isEnabled() and tab._problem.text() == "Add some images."
    tab.set_images([library["base"]])
    assert not export.isEnabled() and tab._problem.text() == "Type the watermark text."
    tab._panel._text_edit.setText("hi")
    assert not export.isEnabled() and "folder" in tab._problem.text()
    tab._out_edit.setText(str(tmp_path))
    assert export.isEnabled() and tab._problem.text() == ""


def test_the_output_folder_can_be_chosen(qtbot, tab, monkeypatch, tmp_path):
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: str(tmp_path))
    button(tab, "Choose folder…").click()
    assert tab._out_edit.text() == str(tmp_path)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_args: "")
    button(tab, "Choose folder…").click()
    assert tab._out_edit.text() == str(tmp_path)


def test_export_writes_every_listed_image_and_remembers_the_settings(qtbot, tab, library, tmp_path):
    statuses = []
    tab.status.connect(statuses.append)
    tab.set_images([library["base"], library["rotated"]])
    out_dir = tmp_path / "out"
    ready_to_export(tab, out_dir)
    tab._export_button.click()
    wait_for_export(qtbot, tab)
    assert sorted(p.name for p in out_dir.iterdir()) == ["base.png", "rotated.jpg"]
    assert statuses[-1] == f"Exported 2 images to {out_dir}."
    assert tab._export_button.text() == "Export" and not tab._progress.isVisible()

    again = WatermarkTab(Thumbnails())  # a new tab starts with the last choices
    qtbot.addWidget(again)
    assert again._panel.settings().text == "© me" and again._out_edit.text() == str(out_dir)


def test_export_can_be_cancelled_and_locks_the_tab_meanwhile(qtbot, tab, library, monkeypatch, tmp_path):
    from dupimg.ui.watermark import export_worker

    started = threading.Event()

    def slow_export(files, _out_dir, _settings, report, cancelled):
        report(0, len(files))
        started.set()
        while not cancelled():
            threading.Event().wait(0.01)
        return ExportResult(cancelled=True)

    monkeypatch.setattr(export_worker, "export_watermarked", slow_export)
    statuses = []
    tab.status.connect(statuses.append)
    tab.set_images([library["base"]])
    ready_to_export(tab, tmp_path)
    tab._export_button.click()
    assert started.wait(5)
    qtbot.waitUntil(lambda: tab._progress.format() == "Exporting 0 / 1")
    assert tab._export_button.text() == "Cancel" and tab._progress.isVisible()
    assert not tab._add_files_button.isEnabled() and not tab._panel.isEnabled()
    tab._export_button.click()
    wait_for_export(qtbot, tab)
    assert statuses[-1] == f"Export cancelled. Exported 0 images to {tmp_path}."
    assert tab._add_files_button.isEnabled()


def test_export_problems_are_reported(qtbot, tab, library, monkeypatch, tmp_path):
    from dupimg.ui.watermark import export_worker

    reported, errors = [], []
    monkeypatch.setattr(dialogs, "show_failed_exports", lambda _parent, result: reported.append(result))
    monkeypatch.setattr(dialogs, "show_export_error", lambda _parent, message: errors.append(message))
    gone = tmp_path / "gone.png"
    make_picture(9).save(gone)
    tab.set_images([gone, library["broken"]])
    gone.unlink()  # removed after it was added
    ready_to_export(tab, tmp_path / "out")
    tab._export_button.click()
    wait_for_export(qtbot, tab)
    assert [path for path, _reason in reported[0].failed] == [gone, library["broken"]]

    def refuse(*_args):
        raise PermissionError("denied")

    monkeypatch.setattr(export_worker, "export_watermarked", refuse)
    tab._export_button.click()
    wait_for_export(qtbot, tab)
    assert errors == ["PermissionError: denied"]


# --- naming the copies -------------------------------------------------------


def test_the_name_example_follows_the_template_start_and_preview(qtbot, library):
    from datetime import datetime

    shown = panel(qtbot)
    assert shown._example.text() == "Example: IMG_1234.jpg"
    shown._name_box.setCurrentText("Trip_{n}")
    shown._start.setValue(7)
    assert shown._example.text() == "Example: Trip_007.jpg"
    shown.set_count(1000)  # numbers 7 to 1006 need four digits
    assert shown._example.text() == "Example: Trip_0007.jpg"

    shown._name_box.setCurrentText("{name}_{date}")
    shown.set_preview(library["base"])
    day = datetime.fromtimestamp(library["base"].stat().st_mtime).strftime("%Y-%m-%d")
    assert shown._example.text() == f"Example: base_{day}.png"


def test_a_preset_name_is_used_and_remembered_in_the_settings(qtbot):
    shown = panel(qtbot, WatermarkSettings(name_template="{folder}_{n}", sequence_start=3))
    assert shown.settings().name_template == "{folder}_{n}" and shown.settings().sequence_start == 3
    with qtbot.waitSignal(shown.changed):
        shown._name_box.setCurrentIndex(shown._name_box.findText("{date}_{n}"))
    assert shown.settings().name_template == "{date}_{n}"


def test_an_invalid_name_blocks_the_export(qtbot, tab, library, tmp_path):
    tab.set_images([library["base"]])
    ready_to_export(tab, tmp_path)
    tab._panel._name_box.setCurrentText("x_{oops}")
    assert not tab._export_button.isEnabled() and tab._problem.text().startswith("Unknown name part {oops}")
    assert tab._panel._example.text() == ""
    tab._panel._name_box.setCurrentText("")
    assert tab._problem.text() == "The file name can't be empty."


def test_the_tab_exports_with_the_chosen_names(qtbot, tab, library, tmp_path):
    tab.set_images([library["rotated"], library["base"]])
    out_dir = tmp_path / "out"
    ready_to_export(tab, out_dir)
    tab._panel._name_box.setCurrentText("Trip_{n}")
    tab._export_button.click()
    wait_for_export(qtbot, tab)
    assert sorted(p.name for p in out_dir.iterdir()) == ["Trip_001.jpg", "Trip_002.png"]
