"""Matching settings: similarity tolerance, the AI switch and same-scene similarity."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget

from ..core import ai
from ..core.grouping import DEFAULT_SCENE_SIMILARITY, DEFAULT_THRESHOLD, MAX_THRESHOLD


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


class ScanSettings(QWidget):
    sliders_changed = Signal()
    ai_toggled = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._threshold = LabeledSlider(
            (0, MAX_THRESHOLD),
            DEFAULT_THRESHOLD,
            lambda value: f"Similarity tolerance: {value}",
            "How different two images may be and still count as duplicates.\n0 = strictest, 16 = loosest.",
        )
        self._scene = LabeledSlider(
            (80, 99),
            round(DEFAULT_SCENE_SIMILARITY * 100),
            lambda value: f"Same-scene similarity: {value / 100:.2f}",
            "How alike two photos taken within two minutes must look to count as the same scene.\n"
            "80 = loosest, 99 = strictest.",
        )
        self._scene.setVisible(False)
        self._ai_box = self._make_ai_box()

        self._threshold.value_changed.connect(self.sliders_changed)
        self._scene.value_changed.connect(self.sliders_changed)
        self._ai_box.toggled.connect(self._on_ai_toggled)

        ai_column = QVBoxLayout()
        ai_column.addWidget(self._ai_box)
        ai_column.addWidget(self._scene)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._threshold)
        layout.addSpacing(16)
        layout.addLayout(ai_column)

    @property
    def threshold(self) -> int:
        return self._threshold.value()

    @property
    def use_ai(self) -> bool:
        return self._ai_box.isChecked()

    @property
    def scene_similarity(self) -> float:
        return self._scene.value() / 100

    def set_scanning(self, scanning: bool) -> None:
        self._threshold.set_slider_enabled(not scanning)
        self._ai_box.setEnabled(not scanning and ai.installed())
        self._scene.set_slider_enabled(not scanning)

    @staticmethod
    def _make_ai_box() -> QCheckBox:
        box = QCheckBox("AI analysis")
        if ai.installed():
            box.setToolTip(
                "Score photos for focus, exposure, closed eyes and looks, and group\n"
                "different shots of the same scene. Runs offline on this computer."
            )
        else:
            box.setEnabled(False)
            box.setToolTip("Needs the optional AI packages: uv sync --extra ai")
        return box

    def _on_ai_toggled(self, checked: bool) -> None:
        self._scene.setVisible(checked)
        self.ai_toggled.emit(checked)
