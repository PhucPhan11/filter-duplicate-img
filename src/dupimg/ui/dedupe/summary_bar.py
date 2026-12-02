"""Bottom bar: totals, skipped files, the watermark shortcut and the one destructive button."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from ...core.dedupe.review import ReviewSession
from ...util import human_size, plural


class SummaryBar(QWidget):
    skipped_clicked = Signal()
    trash_clicked = Signal()
    watermark_clicked = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._totals = QLabel()
        self._skipped_button = QPushButton()
        self._skipped_button.setFlat(True)
        self._skipped_button.setVisible(False)
        self._skipped_button.clicked.connect(self.skipped_clicked)
        self._watermark_button = QPushButton("Watermark kept photos…")
        self._watermark_button.setMinimumHeight(36)
        self._watermark_button.setToolTip("Open the photos you keep in the Watermark tab.")
        self._watermark_button.clicked.connect(self.watermark_clicked)
        self._trash_button = QPushButton("Move to Recycle Bin")
        self._trash_button.setMinimumHeight(36)
        self._trash_button.clicked.connect(self.trash_clicked)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._totals, 1)
        layout.addWidget(self._skipped_button)
        layout.addWidget(self._watermark_button)
        layout.addWidget(self._trash_button)

    def show_totals(self, session: ReviewSession, can_remove: bool) -> None:
        count = len(session.marked)
        if session.listed:
            found = plural(len(session.groups), "group")
            if session.blurry:
                found += f" · {plural(len(session.blurry.images), 'blurry photo')}"
            files = plural(count, "file")
            self._totals.setText(f"{found} · {files} marked for removal ({human_size(session.removal_size)})")
        else:
            self._totals.setText("No duplicate groups." if session.images else "")
        self._trash_button.setEnabled(count > 0 and can_remove)
        self._watermark_button.setEnabled(bool(session.images) and can_remove)

    def show_skipped_count(self, count: int) -> None:
        self._skipped_button.setText(f"{plural(count, 'file')} skipped")
        self._skipped_button.setVisible(count > 0)
