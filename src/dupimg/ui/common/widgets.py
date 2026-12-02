"""Small widgets used by both tabs."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QSlider, QVBoxLayout, QWidget


class LabeledSlider(QWidget):
    """A slider whose label follows the drag; during a drag, `value_changed` waits for the release."""

    value_changed = Signal()

    def __init__(
        self, limits: tuple[int, int], value: int, describe: Callable[[int], str], tooltip: str, parent=None
    ) -> None:
        super().__init__(parent)
        self._describe = describe
        self._label = QLabel(describe(value))
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setRange(*limits)
        self._slider.setValue(value)
        self._slider.setFixedWidth(180)
        self._slider.setTracking(False)  # regroup when released, not on every step
        self._slider.setToolTip(tooltip)
        self._slider.sliderMoved.connect(self._show_value)
        self._slider.valueChanged.connect(self._on_value_changed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)
        layout.addWidget(self._slider)

    def value(self) -> int:
        return self._slider.value()

    def set_slider_enabled(self, enabled: bool) -> None:
        """Enable or disable the slider only; its label is never greyed out."""
        self._slider.setEnabled(enabled)

    def _show_value(self, value: int) -> None:
        self._label.setText(self._describe(value))

    def _on_value_changed(self, value: int) -> None:
        self._show_value(value)
        self.value_changed.emit()
