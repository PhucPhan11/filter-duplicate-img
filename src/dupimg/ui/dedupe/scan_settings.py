"""Matching settings: similarity tolerance, burst shots, the AI switch and same-scene similarity."""

from __future__ import annotations

import sys

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QVBoxLayout, QWidget

from ...core import ai
from ...core.dedupe.bursts import BURST_GAP
from ...core.dedupe.grouping import DEFAULT_SCENE_SIMILARITY, DEFAULT_THRESHOLD, MAX_THRESHOLD
from ..common.widgets import LabeledSlider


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
        self._bursts_box = QCheckBox("Group burst shots")
        self._bursts_box.setChecked(True)
        self._bursts_box.setToolTip(
            f"Also group photos taken up to {BURST_GAP:.0f} seconds apart that show the same view,\n"
            "even when slightly reframed or zoomed. Every shot is kept unless you mark it."
        )
        self._ai_box = self._make_ai_box()

        self._threshold.value_changed.connect(self.sliders_changed)
        self._bursts_box.toggled.connect(self.sliders_changed)
        self._scene.value_changed.connect(self.sliders_changed)
        self._ai_box.toggled.connect(self._on_ai_toggled)

        hash_column = QVBoxLayout()
        hash_column.addWidget(self._threshold)
        hash_column.addWidget(self._bursts_box)
        ai_column = QVBoxLayout()
        ai_column.addWidget(self._ai_box)
        ai_column.addWidget(self._scene)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(hash_column)
        layout.addSpacing(16)
        layout.addLayout(ai_column)

    @property
    def threshold(self) -> int:
        return self._threshold.value()

    @property
    def use_bursts(self) -> bool:
        return self._bursts_box.isChecked()

    @property
    def use_ai(self) -> bool:
        return self._ai_box.isChecked()

    @property
    def scene_similarity(self) -> float:
        return self._scene.value() / 100

    def set_scanning(self, scanning: bool) -> None:
        self._threshold.set_slider_enabled(not scanning)
        self._bursts_box.setEnabled(not scanning)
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
            box.setToolTip(
                "Not included in the .exe. The README explains how to run dupimg with AI."
                if getattr(sys, "frozen", False)
                else "Needs the optional AI packages: uv sync --extra ai"
            )
        return box

    def _on_ai_toggled(self, checked: bool) -> None:
        self._scene.setVisible(checked)
        self.ai_toggled.emit(checked)
