"""Progress bar for a scan. Hidden when no scan is running."""

from __future__ import annotations

from PySide6.QtWidgets import QProgressBar

from ...util import human_size


class ScanProgress(QProgressBar):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setVisible(False)

    def set_scanning(self, scanning: bool) -> None:
        self.setVisible(scanning)
        self.setRange(0, 0)

    def show_progress(self, phase: str, done: int, total: int) -> None:
        """Show one progress report; a total of 0 means the total is not known yet."""
        if phase == "downloading":
            # Bytes overflow the progress bar's int range on big files, so show per mille.
            self.setRange(0, 1000)
            self.setValue(done * 1000 // max(total, 1))
            self.setFormat(f"Downloading AI models {human_size(done)} / {human_size(total)}")
        elif total:
            self.setRange(0, total)
            self.setValue(done)
            self.setFormat(f"{phase.capitalize()} {done} / {total}")
        else:
            self.setRange(0, 0)
