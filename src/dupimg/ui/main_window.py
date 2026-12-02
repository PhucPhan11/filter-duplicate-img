"""Main window: the Find duplicates tab and the Watermark tab, sharing a status bar and thumbnails."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QMainWindow, QTabWidget

from .common.thumbnails import ThumbnailLoader
from .dedupe.tab import DuplicatesTab
from .watermark.tab import WatermarkTab


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Duplicate Image Filter")
        self.resize(1200, 760)

        self._loader = ThumbnailLoader(self)
        self._duplicates = DuplicatesTab(self._loader)
        self._watermark = WatermarkTab(self._loader)
        self._tabs = QTabWidget()
        self._tabs.addTab(self._duplicates, "Find duplicates")
        self._tabs.addTab(self._watermark, "Watermark")
        self.setCentralWidget(self._tabs)

        self._duplicates.status.connect(self.statusBar().showMessage)
        self._duplicates.watermark_requested.connect(self._watermark_kept)
        self._watermark.status.connect(self.statusBar().showMessage)

    def _watermark_kept(self, paths: list[Path]) -> None:
        """Open the photos kept after the review in the Watermark tab."""
        self._watermark.set_images(paths)
        self._tabs.setCurrentWidget(self._watermark)

    def closeEvent(self, event) -> None:
        self._duplicates.shutdown()
        self._watermark.shutdown()
        self._loader.shutdown()
        super().closeEvent(event)
