"""One image in the review pane: thumbnail, file details and a keep/remove toggle."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

from ...core.imaging.hashing import HashedImage
from ...util import human_size

THUMB_SIZE = 260
_KEEP_STYLE = "QPushButton { background: #2e7d32; color: white; font-weight: bold; padding: 6px; }"
_REMOVE_STYLE = "QPushButton { background: #c62828; color: white; font-weight: bold; padding: 6px; }"


def reveal_in_file_manager(path: Path) -> None:
    if sys.platform == "win32":
        subprocess.Popen(f'explorer /select,"{path}"')
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))


class _Thumbnail(QLabel):
    double_clicked = Signal()

    def mouseDoubleClickEvent(self, event) -> None:
        self.double_clicked.emit()


class ImageCard(QFrame):
    remove_toggled = Signal(object, bool)  # Path, marked for removal

    def __init__(self, image: HashedImage, suggested: bool, removed: bool, verdict: str = "", parent=None) -> None:
        super().__init__(parent)
        self.path = image.file.path
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFixedWidth(THUMB_SIZE + 24)

        self.thumbnail = self._make_thumbnail()
        self._toggle = QPushButton()
        self._toggle.setCheckable(True)
        self._toggle.clicked.connect(lambda checked: self.remove_toggled.emit(self.path, checked))
        self.set_removed(removed)
        reveal = QPushButton("Show in folder")
        reveal.clicked.connect(lambda: reveal_in_file_manager(self.path))

        layout = QVBoxLayout(self)
        layout.addWidget(self.thumbnail)
        layout.addWidget(self._make_name_label(suggested))
        layout.addWidget(self._make_details_label(image))
        layout.addWidget(self._make_folder_label())
        if verdict:
            layout.addWidget(self._make_verdict_label(verdict))
        layout.addStretch(1)
        layout.addWidget(self._toggle)
        layout.addWidget(reveal)

    def set_removed(self, removed: bool) -> None:
        self._toggle.setChecked(removed)
        self._toggle.setText("Remove" if removed else "Keep")
        self._toggle.setStyleSheet(_REMOVE_STYLE if removed else _KEEP_STYLE)

    def _make_thumbnail(self) -> _Thumbnail:
        thumbnail = _Thumbnail("Loading…")
        thumbnail.setFixedSize(THUMB_SIZE, THUMB_SIZE)
        thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumbnail.setToolTip("Double-click to open")
        thumbnail.double_clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.path))))
        return thumbnail

    def _make_name_label(self, suggested: bool) -> QLabel:
        label = QLabel(self.path.name + ("  ★ suggested" if suggested else ""))
        label.setStyleSheet("font-weight: bold;")
        label.setWordWrap(True)
        return label

    def _make_details_label(self, image: HashedImage) -> QLabel:
        modified = datetime.fromtimestamp(image.file.mtime_ns / 1e9).strftime("%Y-%m-%d %H:%M")
        suffix = self.path.suffix.lstrip(".").upper()
        size = human_size(image.file.size)
        return QLabel(f"{image.width} × {image.height} · {size} · {suffix}\nModified {modified}")

    def _make_folder_label(self) -> QLabel:
        label = QLabel(str(self.path.parent))
        label.setWordWrap(True)
        label.setToolTip(str(self.path))
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        label.setStyleSheet("color: gray;")
        return label

    @staticmethod
    def _make_verdict_label(verdict: str) -> QLabel:
        label = QLabel(verdict)
        label.setWordWrap(True)
        label.setToolTip("AI quality score: looks, focus, closed eyes and exposure, compared within this group.")
        return label
