"""Watermark tab: pick any images, choose a logo and/or text, and export marked copies."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PySide6.QtCore import QPoint, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...core.imaging.scanner import IMAGE_EXTENSIONS
from ...core.watermark.export import ExportResult, collect_images
from ...core.watermark.settings import load_settings, save_settings
from ...util import plural
from ..common import dialogs
from ..common.thumbnails import ThumbnailLoader
from .export_worker import ExportWorker
from .panel import WatermarkPanel

_ICON = 40
_FILE_FILTER = "Images ({})".format(" ".join(f"*{ext}" for ext in sorted(IMAGE_EXTENSIONS)))


class ImageList(QListWidget):
    """The chosen images, each with a thumbnail loaded only while its row is on screen."""

    def __init__(self, loader: ThumbnailLoader, parent=None) -> None:
        super().__init__(parent)
        self._loader = loader
        self._row_of: dict[str, int] = {}
        self.setIconSize(QSize(_ICON, _ICON))
        self.setUniformItemSizes(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setMinimumWidth(260)
        loader.loaded.connect(self._on_thumbnail)
        self.verticalScrollBar().valueChanged.connect(self._load_visible)

    def paths(self) -> list[Path]:
        return [Path(self.item(row).data(Qt.ItemDataRole.UserRole)) for row in range(self.count())]

    def add_paths(self, paths: Iterable[Path]) -> int:
        """Append the paths not listed yet; returns how many were added."""
        added = 0
        for path in paths:
            if str(path) in self._row_of:
                continue
            item = QListWidgetItem(path.name)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            item.setSizeHint(QSize(0, _ICON + 6))
            self._row_of[str(path)] = self.count()
            self.addItem(item)
            added += 1
        QTimer.singleShot(0, self._load_visible)  # rows have no geometry until laid out
        return added

    def remove_rows(self, rows: Iterable[int]) -> None:
        for row in sorted(rows, reverse=True):
            self.takeItem(row)
        self._reindex()

    def clear(self) -> None:
        super().clear()
        self._row_of = {}

    def _reindex(self) -> None:
        self._row_of = {self.item(row).data(Qt.ItemDataRole.UserRole): row for row in range(self.count())}

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._load_visible()

    def _load_visible(self) -> None:
        if not self.count():
            return
        first = max(self.indexAt(QPoint(4, 4)).row(), 0)
        last = self.indexAt(QPoint(4, self.viewport().height() - 4)).row()
        if last < 0:
            last = self.count() - 1
        for row in range(first, last + 1):
            if self.item(row).icon().isNull():
                self._set_icon(row)

    def _set_icon(self, row: int) -> None:
        pixmap = self._loader.get(self.item(row).data(Qt.ItemDataRole.UserRole), _ICON)
        if pixmap is not None and not pixmap.isNull():
            self.item(row).setIcon(QIcon(pixmap))

    def _on_thumbnail(self, path: str, size: int) -> None:
        row = self._row_of.get(path)
        if size == _ICON and row is not None:
            self._set_icon(row)


class WatermarkTab(QWidget):
    status = Signal(str)  # a message for the window's status bar

    def __init__(self, loader: ThumbnailLoader, parent=None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        settings, out_dir = load_settings()
        self._worker: ExportWorker | None = None

        self._list = ImageList(loader)
        self._count = QLabel()
        self._add_files_button = QPushButton("Add images…")
        self._add_folder_button = QPushButton("Add folder…")
        self._remove_button = QPushButton("Remove")
        self._clear_button = QPushButton("Clear")
        self._panel = WatermarkPanel(settings)
        self._out_edit = QLineEdit(str(out_dir) if out_dir else "")
        self._out_edit.setPlaceholderText("Choose where the copies go")
        self._out_button = QPushButton("Choose folder…")
        self._problem = QLabel()
        self._problem.setStyleSheet("color: #c0392b")
        self._progress = QProgressBar()
        self._progress.setVisible(False)
        self._export_button = QPushButton("Export")
        self._export_button.setMinimumHeight(36)
        self._export_button.setMinimumWidth(120)

        self._lay_out()
        self._connect()
        self._refresh()

    # --- the image list ------------------------------------------------------

    def paths(self) -> list[Path]:
        return self._list.paths()

    def add_paths(self, paths: Iterable[str | Path]) -> None:
        """Add images, and every image inside folders. Anything else is ignored, with a note."""
        found, skipped = collect_images(paths)
        was_empty = not self._list.count()
        self._list.add_paths(file.path for file in found)
        if was_empty and self._list.count():
            self._list.setCurrentRow(0)
        if skipped:
            self.status.emit(f"Ignored {plural(len(skipped), 'file')} that could not be read or are not images.")
        self._refresh()

    def set_images(self, paths: Iterable[str | Path]) -> None:
        """Replace the list, e.g. with the photos kept after a duplicate review."""
        self._list.clear()
        self.add_paths(paths)

    def dragEnterEvent(self, event) -> None:
        if self._worker is None and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        self.add_paths(url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile())
        event.acceptProposedAction()

    def _add_files(self) -> None:
        files, _filter = QFileDialog.getOpenFileNames(self.window(), "Choose images to watermark", "", _FILE_FILTER)
        if files:
            self.add_paths(files)

    def _add_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self.window(), "Choose a folder of images to watermark")
        if folder:
            self.add_paths([folder])

    def _remove_selected(self) -> None:
        self._list.remove_rows(index.row() for index in self._list.selectedIndexes())
        self._refresh()

    def _clear(self) -> None:
        self._list.clear()
        self._refresh()

    def _show_current(self) -> None:
        item = self._list.currentItem()
        self._panel.set_preview(Path(item.data(Qt.ItemDataRole.UserRole)) if item else None)

    # --- building ------------------------------------------------------------

    def _lay_out(self) -> None:
        list_buttons = QHBoxLayout()
        for button in (self._add_files_button, self._add_folder_button, self._remove_button, self._clear_button):
            list_buttons.addWidget(button)
        left = QVBoxLayout()
        left.addLayout(list_buttons)
        hint = QLabel("Add images or folders, or drop them here.")
        hint.setWordWrap(True)
        left.addWidget(hint)
        left.addWidget(self._list, 1)
        left.addWidget(self._count)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("Save to:"))
        out_row.addWidget(self._out_edit, 1)
        out_row.addWidget(self._out_button)
        export_row = QHBoxLayout()
        export_row.addWidget(self._problem, 1)
        export_row.addWidget(self._export_button)
        note = QLabel(
            "Copies keep each image's format, size and metadata (RAW files become JPEG). "
            "Originals are never changed, and existing files are never replaced."
        )
        note.setWordWrap(True)
        right = QVBoxLayout()
        right.addWidget(self._panel, 1)
        right.addWidget(note)
        right.addLayout(out_row)
        right.addWidget(self._progress)
        right.addLayout(export_row)

        layout = QHBoxLayout(self)
        layout.addLayout(left, 1)
        layout.addSpacing(12)
        layout.addLayout(right, 2)

    def _connect(self) -> None:
        self._add_files_button.clicked.connect(self._add_files)
        self._add_folder_button.clicked.connect(self._add_folder)
        self._remove_button.clicked.connect(self._remove_selected)
        self._clear_button.clicked.connect(self._clear)
        self._list.currentRowChanged.connect(self._show_current)
        self._list.itemSelectionChanged.connect(self._refresh)
        self._panel.changed.connect(self._refresh)
        self._out_button.clicked.connect(self._choose_output)
        self._out_edit.textChanged.connect(self._refresh)
        self._export_button.clicked.connect(self._export_or_cancel)

    def _choose_output(self) -> None:
        folder = QFileDialog.getExistingDirectory(self.window(), "Save watermarked copies to", self._out_edit.text())
        if folder:
            self._out_edit.setText(folder)

    def _output_dir(self) -> Path | None:
        text = self._out_edit.text().strip()
        return Path(text) if text else None

    def _problem_text(self) -> str:
        if not self._list.count():
            return "Add some images."
        if problem := self._panel.problem():
            return problem
        if self._output_dir() is None:
            return "Choose a folder to save the copies to."
        return ""

    def _refresh(self) -> None:
        count = self._list.count()
        self._count.setText(plural(count, "image") if count else "")
        self._panel.set_count(count)
        busy = self._worker is not None
        problem = "" if busy else self._problem_text()
        self._problem.setText(problem)
        self._export_button.setText("Cancel" if busy else "Export")
        self._export_button.setEnabled(busy or not problem)
        self._remove_button.setEnabled(not busy and bool(self._list.selectedItems()))
        for widget in (self._add_files_button, self._add_folder_button, self._clear_button, self._panel):
            widget.setEnabled(not busy)
        self._out_edit.setEnabled(not busy)
        self._out_button.setEnabled(not busy)
        self._clear_button.setEnabled(not busy and count > 0)

    # --- export --------------------------------------------------------------

    def _export_or_cancel(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._export_button.setEnabled(False)
            return
        settings, out_dir = self._panel.settings(), self._output_dir()
        save_settings(settings, out_dir)
        files, skipped = collect_images(self.paths())  # sizes and times as they are now
        worker = ExportWorker(files, out_dir, settings, self)
        worker.progress.connect(self._on_progress)
        worker.done.connect(lambda result: self._on_done(result, skipped))
        worker.failed.connect(lambda message: dialogs.show_export_error(self, message))
        worker.finished.connect(self._on_finished)
        self._worker = worker
        self._progress.setRange(0, 0)
        self._progress.setVisible(True)
        self._refresh()
        worker.start()

    def _on_progress(self, done: int, total: int) -> None:
        self._progress.setRange(0, max(total, 1))
        self._progress.setValue(done)
        self._progress.setFormat(f"Exporting {done} / {total}")

    def _on_done(self, result: ExportResult, skipped: list[tuple[Path, str]]) -> None:
        result.failed[:0] = skipped  # files that vanished since they were added
        message = f"Exported {plural(len(result.written), 'image')} to {self._worker.out_dir}."
        self.status.emit(("Export cancelled. " if result.cancelled else "") + message)
        if result.failed:
            dialogs.show_failed_exports(self, result)

    def _on_finished(self) -> None:
        self._worker.deleteLater()
        self._worker = None
        self._progress.setVisible(False)
        self._refresh()

    def shutdown(self) -> None:
        if self._worker is not None:
            self._worker.cancel()
            self._worker.wait()
