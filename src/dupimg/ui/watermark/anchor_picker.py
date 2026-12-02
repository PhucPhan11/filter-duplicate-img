"""A 3 x 3 grid of buttons for choosing where a watermark goes."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QButtonGroup, QGridLayout, QPushButton, QWidget

from ...core.watermark.settings import ANCHORS


class AnchorPicker(QWidget):
    """A 3 × 3 grid of buttons for choosing where a mark goes."""

    changed = Signal()

    def __init__(self, chosen: str, parent=None) -> None:
        super().__init__(parent)
        self._buttons = QButtonGroup(self)
        grid = QGridLayout(self)
        grid.setSpacing(2)
        grid.setContentsMargins(0, 0, 0, 0)
        for index, anchor in enumerate(ANCHORS):
            button = QPushButton()
            button.setCheckable(True)
            button.setFixedSize(26, 26)
            button.setToolTip(anchor.replace("-", " "))
            self._buttons.addButton(button, index)
            grid.addWidget(button, index // 3, index % 3)
        self.set_value(chosen)
        self.setFixedSize(self.sizeHint())
        self._buttons.idClicked.connect(self.changed)

    def value(self) -> str:
        return ANCHORS[max(0, self._buttons.checkedId())]

    def set_value(self, anchor: str) -> None:
        self._buttons.button(ANCHORS.index(anchor) if anchor in ANCHORS else 8).setChecked(True)

    def button(self, anchor: str) -> QPushButton:
        return self._buttons.button(ANCHORS.index(anchor))
