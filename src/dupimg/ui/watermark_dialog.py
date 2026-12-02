"""Choose a logo, text and placement for the watermark, with a live preview."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.hashing import load_upright
from ..core.watermark import ANCHORS, WatermarkSettings, apply_watermark, load_logo
from .scan_settings import LabeledSlider
from .thumbnails import to_qimage

PREVIEW_SIZE = 480


class WatermarkDialog(QDialog):
    def __init__(
        self, settings: WatermarkSettings, out_dir: Path | None, preview_path: Path | None, parent=None
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export with watermark")
        self._color = settings.text_color
        self._logo: Image.Image | None = None
        self._logo_error = ""
        self._photo = self._load_preview_photo(preview_path)

        self._logo_edit = QLineEdit(settings.logo_path or "")
        self._logo_edit.setPlaceholderText("No logo")
        self._logo_edit.setReadOnly(True)
        self._logo_button = QPushButton("Choose logo…")
        self._clear_logo_button = QPushButton("Clear")
        self._logo_scale = LabeledSlider(
            (2, 60), round(settings.logo_scale * 100), lambda v: f"Logo size: {v}%", "Logo size, relative to the photo."
        )
        self._text_edit = QLineEdit(settings.text)
        self._text_edit.setPlaceholderText("e.g. © Your Name 2026")
        self._text_size = LabeledSlider(
            (5, 150), round(settings.text_size * 1000), lambda v: f"Text size: {v / 10:.1f}%", "Text height."
        )
        self._color_button = QPushButton()
        self._opacity = LabeledSlider(
            (5, 100), round(settings.opacity * 100), lambda v: f"Opacity: {v}%", "How strongly the mark shows."
        )
        self._margin = LabeledSlider(
            (0, 20), round(settings.margin * 100), lambda v: f"Margin: {v}%", "Distance from the photo's edge."
        )
        self._anchors = QButtonGroup(self)
        anchor_grid = QGridLayout()
        anchor_grid.setSpacing(2)
        for index, anchor in enumerate(ANCHORS):
            button = QPushButton()
            button.setCheckable(True)
            button.setFixedSize(28, 28)
            button.setToolTip(anchor.replace("-", " "))
            button.setChecked(anchor == settings.anchor)
            self._anchors.addButton(button, index)
            anchor_grid.addWidget(button, index // 3, index % 3)
        self._quality = QSpinBox()
        self._quality.setRange(50, 100)
        self._quality.setValue(settings.jpeg_quality)
        self._quality.setMaximumWidth(80)
        self._quality.setToolTip("Used for JPEG, WebP and HEIC files.")
        self._out_edit = QLineEdit(str(out_dir) if out_dir else "")
        self._out_edit.setPlaceholderText("Choose where the copies go")
        self._out_button = QPushButton("Choose folder…")
        self._preview = QLabel()
        self._preview.setFixedSize(PREVIEW_SIZE, PREVIEW_SIZE)
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._problem = QLabel()
        self._problem.setStyleSheet("color: #c0392b")
        self._buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self._export_button = self._buttons.addButton("Export", QDialogButtonBox.ButtonRole.AcceptRole)

        self._lay_out(anchor_grid)
        self._connect()
        self._show_color()
        self._reload_logo()

    # --- results -----------------------------------------------------------

    def settings(self) -> WatermarkSettings:
        return WatermarkSettings(
            logo_path=self._logo_edit.text() or None,
            logo_scale=self._logo_scale.value() / 100,
            text=self._text_edit.text(),
            text_size=self._text_size.value() / 1000,
            text_color=self._color,
            opacity=self._opacity.value() / 100,
            anchor=ANCHORS[max(0, self._anchors.checkedId())],
            margin=self._margin.value() / 100,
            jpeg_quality=self._quality.value(),
        )

    def output_dir(self) -> Path | None:
        text = self._out_edit.text().strip()
        return Path(text) if text else None

    # --- building ----------------------------------------------------------

    def _lay_out(self, anchor_grid: QGridLayout) -> None:
        logo_row = QHBoxLayout()
        logo_row.addWidget(self._logo_edit, 1)
        logo_row.addWidget(self._logo_button)
        logo_row.addWidget(self._clear_logo_button)
        text_row = QHBoxLayout()
        text_row.addWidget(self._text_edit, 1)
        text_row.addWidget(self._color_button)
        out_row = QHBoxLayout()
        out_row.addWidget(self._out_edit, 1)
        out_row.addWidget(self._out_button)
        anchor_grid.setContentsMargins(0, 0, 0, 0)
        anchor_box = QWidget()
        anchor_box.setLayout(anchor_grid)
        anchor_box.setFixedSize(anchor_box.sizeHint())
        for edit in (self._logo_edit, self._text_edit, self._out_edit):
            edit.setMinimumWidth(240)

        form = QFormLayout()
        form.addRow("Logo:", logo_row)
        form.addRow("", self._logo_scale)
        form.addRow("Text:", text_row)
        form.addRow("", self._text_size)
        form.addRow("", self._opacity)
        form.addRow("Position:", anchor_box)
        form.addRow("", self._margin)
        form.addRow("JPEG quality:", self._quality)
        form.addRow("Save to:", out_row)
        note = QLabel("Copies keep each photo's format, size and metadata. Originals are not changed.")
        note.setWordWrap(True)
        form.addRow(note)

        right = QVBoxLayout()
        right.addWidget(self._preview)
        right.addWidget(self._problem)
        right.addStretch(1)
        columns = QHBoxLayout()
        columns.addLayout(form, 1)
        columns.addLayout(right)
        layout = QVBoxLayout(self)
        layout.addLayout(columns)
        layout.addWidget(self._buttons)

    def _connect(self) -> None:
        self._logo_button.clicked.connect(self._choose_logo)
        self._clear_logo_button.clicked.connect(self._clear_logo)
        self._color_button.clicked.connect(self._choose_color)
        self._out_button.clicked.connect(self._choose_output)
        self._out_edit.textChanged.connect(self._refresh)
        self._text_edit.textChanged.connect(self._refresh)
        self._anchors.idClicked.connect(self._refresh)
        for slider in (self._logo_scale, self._text_size, self._opacity, self._margin):
            slider.value_changed.connect(self._refresh)
        self._buttons.accepted.connect(self.accept)
        self._buttons.rejected.connect(self.reject)

    @staticmethod
    def _load_preview_photo(path: Path | None) -> Image.Image | None:
        if path is None:
            return None
        try:
            photo = load_upright(path, min_size=(PREVIEW_SIZE, PREVIEW_SIZE))[0]
        except Exception:  # the preview is a convenience; the export reports real errors
            return None
        photo.thumbnail((PREVIEW_SIZE, PREVIEW_SIZE))
        return photo

    # --- reacting ----------------------------------------------------------

    def _choose_logo(self) -> None:
        path, _filter = QFileDialog.getOpenFileName(
            self, "Choose a logo", self._logo_edit.text(), "Images (*.png *.webp *.jpg *.jpeg *.bmp *.gif *.tif *.tiff)"
        )
        if path:
            self._logo_edit.setText(path)
            self._reload_logo()

    def _clear_logo(self) -> None:
        self._logo_edit.clear()
        self._reload_logo()

    def _reload_logo(self) -> None:
        self._logo, self._logo_error = None, ""
        if path := self._logo_edit.text():
            try:
                self._logo = load_logo(path)
            except Exception as exc:
                self._logo_error = f"The logo can't be read: {exc}"
        self._refresh()

    def _choose_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._color), self, "Text colour")
        if color.isValid():
            self._color = color.name()
            self._show_color()
            self._refresh()

    def _show_color(self) -> None:
        self._color_button.setText(self._color)
        self._color_button.setStyleSheet(f"background: {self._color}")

    def _choose_output(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Save watermarked copies to", self._out_edit.text())
        if folder:
            self._out_edit.setText(folder)

    def _refresh(self) -> None:
        settings = self.settings()
        problem = self._logo_error
        if not problem and settings.is_empty:
            problem = "Choose a logo or type some text."
        elif not problem and self.output_dir() is None:
            problem = "Choose a folder to save the copies to."
        self._problem.setText(problem)
        self._export_button.setEnabled(not problem)
        if self._photo is None:
            self._preview.setText("No preview")
            return
        marked = apply_watermark(self._photo, settings, self._logo)
        self._preview.setPixmap(QPixmap.fromImage(to_qimage(marked)))
