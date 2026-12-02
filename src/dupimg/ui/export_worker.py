"""Runs a watermark export off the GUI thread."""

from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from ..core.hashing import HashedImage
from ..core.watermark import WatermarkSettings, export_watermarked


class ExportWorker(QThread):
    progress = Signal(int, int)  # done, total
    done = Signal(object)  # ExportResult
    failed = Signal(str)

    def __init__(
        self, images: list[HashedImage], out_dir: Path, settings: WatermarkSettings, parent=None
    ) -> None:
        super().__init__(parent)
        self._images = images
        self.out_dir = out_dir
        self._settings = settings
        self._cancel = False
        self._last_report = 0.0

    def cancel(self) -> None:
        self._cancel = True

    def _report(self, done: int, total: int) -> None:
        now = time.monotonic()
        if done == total or now - self._last_report >= 0.05:
            self._last_report = now
            self.progress.emit(done, total)

    def run(self) -> None:
        try:
            result = export_watermarked(
                self._images, self.out_dir, self._settings, self._report, lambda: self._cancel
            )
        except Exception as exc:
            self.failed.emit(f"{type(exc).__name__}: {exc}")
        else:
            self.done.emit(result)
