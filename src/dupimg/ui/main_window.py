"""Main window: a duplicate-finding tab (scan, review, Recycle Bin) and a watermark tab."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QPushButton, QSplitter, QTabWidget, QVBoxLayout, QWidget

from ..core.actions import remove_from_groups
from ..core.ai import models
from ..core.grouping import DuplicateGroup
from ..core.pipeline import ScanResult
from ..core.review import ReviewSession
from ..core.scanner import Skipped
from ..util import plural
from . import dialogs
from .folder_picker import FolderPicker
from .group_list import GroupList
from .group_view import GroupView
from .scan_progress import ScanProgress
from .scan_settings import ScanSettings
from .summary_bar import SummaryBar
from .thumbnails import ThumbnailLoader
from .watermark_tab import WatermarkTab
from .worker import ScanWorker


@contextmanager
def _wait_cursor() -> Iterator[None]:
    QGuiApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        yield
    finally:
        QGuiApplication.restoreOverrideCursor()


class MainWindow(QMainWindow):
    """Connects the widgets to the review session, and runs scans."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Duplicate Image Filter")
        self.resize(1200, 760)

        self._session = ReviewSession()
        self._skipped: Skipped = []
        self._worker: ScanWorker | None = None
        self._loader = ThumbnailLoader(self)

        self._create_widgets()
        self._connect_signals()
        self._lay_out_widgets()
        self._update_totals()

    # --- building the window ----------------------------------------------

    def _create_widgets(self) -> None:
        self._folder_picker = FolderPicker()
        self._settings = ScanSettings()
        self._scan_button = QPushButton("Scan")
        self._scan_button.setMinimumHeight(48)
        self._scan_button.setMinimumWidth(100)
        self._progress = ScanProgress()
        self._group_list = GroupList(self._loader)
        self._group_view = GroupView(self._loader)
        self._summary = SummaryBar()
        self._watermark = WatermarkTab(self._loader)
        self._tabs = QTabWidget()

    def _connect_signals(self) -> None:
        self._settings.sliders_changed.connect(self._on_sliders_changed)
        self._settings.ai_toggled.connect(self._on_ai_toggled)
        self._scan_button.clicked.connect(self._scan_or_cancel)
        self._group_list.currentRowChanged.connect(self._show_current_group)
        self._group_view.remove_toggled.connect(self._on_remove_toggled)
        self._group_view.keep_all_requested.connect(self._keep_all_in_current_group)
        self._summary.skipped_clicked.connect(lambda: dialogs.show_skipped(self, self._skipped))
        self._summary.trash_clicked.connect(self._move_to_recycle_bin)
        self._summary.watermark_clicked.connect(self._watermark_kept)
        self._watermark.status.connect(self.statusBar().showMessage)

    def _lay_out_widgets(self) -> None:
        top = QHBoxLayout()
        top.addWidget(self._folder_picker, 1)
        top.addSpacing(16)
        top.addWidget(self._settings)
        top.addSpacing(16)
        top.addWidget(self._scan_button)

        splitter = QSplitter()
        splitter.addWidget(self._group_list)
        splitter.addWidget(self._group_view)
        splitter.setStretchFactor(1, 1)

        duplicates = QWidget()
        layout = QVBoxLayout(duplicates)
        layout.addLayout(top)
        layout.addWidget(self._progress)
        layout.addWidget(splitter, 1)
        layout.addWidget(self._summary)
        self._tabs.addTab(duplicates, "Find duplicates")
        self._tabs.addTab(self._watermark, "Watermark")
        self.setCentralWidget(self._tabs)

    # --- scanning ---------------------------------------------------------

    def _scan_or_cancel(self) -> None:
        if self._worker:
            self._worker.cancel()
            self._scan_button.setEnabled(False)
            return
        if not self._folder_picker.folders():
            self._folder_picker.add_folder()
        folders = self._folder_picker.folders()
        if not folders:
            return
        analyze = self._settings.use_ai
        if analyze and (missing := models.missing()) and not dialogs.confirm_model_download(self, missing):
            return
        self._start_scan(folders, analyze)

    def _start_scan(self, folders: list[str], analyze: bool) -> None:
        worker = ScanWorker(folders, analyze, self)
        worker.progress.connect(self._on_progress)
        worker.done.connect(self._on_scan_done)
        worker.cancelled.connect(lambda: self.statusBar().showMessage("Scan cancelled.", 5000))
        worker.failed.connect(lambda message: dialogs.show_scan_error(self, message))
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        self._set_scanning(True)  # after setting the worker, which is what blocks removal
        worker.start()

    def _set_scanning(self, scanning: bool) -> None:
        self._scan_button.setText("Cancel" if scanning else "Scan")
        self._scan_button.setEnabled(True)
        self._progress.set_scanning(scanning)
        self._settings.set_scanning(scanning)
        self._folder_picker.setEnabled(not scanning)
        self._update_totals()

    def _on_progress(self, phase: str, done: int, total: int) -> None:
        self._progress.show_progress(phase, done, total)
        if not total and phase != "downloading":
            self.statusBar().showMessage(f"Found {done} images…")

    def _on_scan_done(self, result: ScanResult) -> None:
        self._loader.clear()  # files may have changed since the last scan
        self._session.load(result)  # keeps the old groups, so _regroup can find the selected one
        self._skipped = result.skipped
        self._summary.show_skipped_count(len(result.skipped))
        self._regroup()
        images = plural(len(self._session.images), "image")
        groups = plural(len(self._session.groups), "duplicate group")
        self.statusBar().showMessage(f"Scanned {images}, found {groups}.")

    def _on_worker_finished(self) -> None:
        self._worker.deleteLater()
        self._worker = None
        self._set_scanning(False)

    # --- grouping and review ----------------------------------------------

    def _on_sliders_changed(self) -> None:
        if self._session.images:
            self._regroup()

    def _on_ai_toggled(self, checked: bool) -> None:
        if not self._session.images:
            return
        if checked and not any(image.analysis for image in self._session.images):
            self.statusBar().showMessage("Press Scan again to run the AI analysis on these folders.", 8000)
        self._regroup()

    def _regroup(self) -> None:
        """Rebuild the groups with the current settings, and select the same group again if possible."""
        current = self._current_group()
        anchor = current.keeper.file.path if current else None
        with _wait_cursor():
            self._session.regroup(self._settings.threshold, self._settings.use_ai, self._settings.scene_similarity)

        # The session is updated first: changing the list can already show a group.
        self._group_list.set_groups(self._session.groups)
        if self._session.groups:
            self._group_list.setCurrentRow(self._row_containing(anchor))
        else:
            self._group_view.show_group(None, ())
        self._update_totals()

    def _row_containing(self, path: Path | None) -> int:
        """The row of the group holding `path`, or the first row if no group does."""
        for row, group in enumerate(self._session.groups):
            if any(image.file.path == path for image in group.images):
                return row
        return 0

    def _current_group(self) -> DuplicateGroup | None:
        row = self._group_list.currentRow()
        groups = self._session.groups
        return groups[row] if 0 <= row < len(groups) else None

    def _show_current_group(self) -> None:
        self._group_view.show_group(self._current_group(), self._session.marked)

    def _on_remove_toggled(self, path: Path, removed: bool) -> None:
        group = self._current_group()
        if group is None:
            return
        if not self._session.set_removed(group, path, removed):
            self._group_view.set_removed(path, False)
            self.statusBar().showMessage("At least one file in each group has to be kept.", 5000)
            return
        self._group_view.set_removed(path, removed)
        self._update_totals()

    def _keep_all_in_current_group(self) -> None:
        group = self._current_group()
        if group is None:
            return
        self._session.keep_all(group)
        for image in group.images:
            self._group_view.set_removed(image.file.path, False)
        self._update_totals()

    def _update_totals(self) -> None:
        self._summary.show_totals(self._session, can_remove=self._worker is None)

    # --- removal ----------------------------------------------------------

    def _move_to_recycle_bin(self) -> None:
        session = self._session
        if not dialogs.confirm_removal(self, len(session.marked), session.removal_size):
            return
        with _wait_cursor():
            result = remove_from_groups(session.groups, session.marked)

        # Drop everything we tried to remove: failures are gone, changed, or need a rescan.
        attempted = set(result.trashed) | {path for path, _reason in result.failed}
        session.forget(attempted)
        self._loader.forget(attempted)
        self._regroup()

        self.statusBar().showMessage(f"Moved {plural(len(result.trashed), 'file')} to the Recycle Bin.")
        if result.failed:
            dialogs.show_failed_removals(self, result)

    # --- watermark ----------------------------------------------------------

    def _watermark_kept(self) -> None:
        """Open the photos kept after the review in the Watermark tab."""
        self._watermark.set_images(image.file.path for image in self._session.kept())
        self._tabs.setCurrentWidget(self._watermark)

    def closeEvent(self, event) -> None:
        if self._worker:
            self._worker.cancel()
            self._worker.wait()
        self._watermark.shutdown()
        self._loader.shutdown()
        super().closeEvent(event)
