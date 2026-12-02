"""Watermark settings (logo, text, placement) with a live preview of one photo."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QWidget,
)

from ..core.hashing import load_upright
from ..core.watermark import (
    ANCHORS,
    NAME_TOKENS,
    WatermarkSettings,
    apply_watermark,
    load_logo,
    output_suffix,
    render_name,
    taken_or_modified,
    template_problem,
)
from .scan_settings import LabeledSlider
from .thumbnails import to_qimage

PREVIEW_SIZE = 420
NAME_PRESETS = ("{name}", "{name}_wm", "{date}_{n}", "{folder}_{n}", "{date}_{time}_{name}")
_EXAMPLE_SOURCE = Path("Photos/IMG_1234.jpg")  # shown when no image is previewed


class WatermarkPanel(QWidget):
    """Emits `changed` whenever the settings, and so the preview, change."""

    changed = Signal()

    def __init__(self, settings: WatermarkSettings, parent=None) -> None:
        super().__init__(parent)
        self._color = settings.text_color
        self._logo: Image.Image | None = None
        self._logo_error = ""
        self._photo: Image.Image | None = None
        self._photo_path: Path | None = None
        self._photo_time: datetime | None = None
        self._count = 1  # how many images will be exported, for the padding of {n}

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
        self._anchor_box = self._make_anchor_grid(settings.anchor)
        self._quality = QSpinBox()
        self._quality.setRange(50, 100)
        self._quality.setValue(settings.jpeg_quality)
        self._quality.setMaximumWidth(80)
        self._quality.setToolTip("Used for JPEG, WebP and HEIC files.")
        self._name_box = QComboBox()
        self._name_box.setEditable(True)
        self._name_box.addItems(NAME_PRESETS)
        self._name_box.setCurrentText(settings.name_template)
        self._name_box.setMinimumWidth(200)
        self._name_box.setToolTip(
            "Name of each copy. Mix your own text with:\n"
            + "\n".join(f"{{{token}}}  {meaning}" for token, meaning in NAME_TOKENS.items())
        )
        self._start = QSpinBox()
        self._start.setRange(0, 99999)
        self._start.setValue(settings.sequence_start)
        self._start.setToolTip("The number {n} gives the first image.")
        self._example = QLabel()
        self._preview = QLabel()
        self._preview.setFixedSize(PREVIEW_SIZE, PREVIEW_SIZE)
        self._preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview.setStyleSheet("background: palette(dark)")

        self._lay_out()
        self._connect()
        self._show_color()
        self._reload_logo()
        self._show_example()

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
            name_template=self._name_box.currentText(),
            sequence_start=self._start.value(),
        )

    def problem(self) -> str:
        """Why these settings cannot be used yet, or "" if they can."""
        if self._logo_error:
            return self._logo_error
        if self.settings().is_empty:
            return "Choose a logo or type some text."
        return template_problem(self._name_box.currentText())

    def set_preview(self, path: Path | None) -> None:
        """Show the watermark on this photo (or nothing, for None), and name it in the example."""
        self._photo, self._photo_path, self._photo_time = None, path, None
        if path is not None:
            try:
                self._photo = load_upright(path, min_size=(PREVIEW_SIZE, PREVIEW_SIZE))[0]
            except Exception:  # the preview is a convenience; the export reports real errors
                pass
            else:
                self._photo.thumbnail((PREVIEW_SIZE, PREVIEW_SIZE))
            try:
                self._photo_time = taken_or_modified(self._photo.info.get("taken_at") if self._photo else None, path)
            except OSError:
                pass
        self._show_preview()
        self._show_example()

    def set_count(self, count: int) -> None:
        """How many images will be exported, so the example pads {n} the same way."""
        self._count = max(count, 1)
        self._show_example()

    # --- building ----------------------------------------------------------

    def _make_anchor_grid(self, chosen: str) -> QWidget:
        grid = QGridLayout()
        grid.setSpacing(2)
        grid.setContentsMargins(0, 0, 0, 0)
        for index, anchor in enumerate(ANCHORS):
            button = QPushButton()
            button.setCheckable(True)
            button.setFixedSize(28, 28)
            button.setToolTip(anchor.replace("-", " "))
            button.setChecked(anchor == chosen)
            self._anchors.addButton(button, index)
            grid.addWidget(button, index // 3, index % 3)
        box = QWidget()
        box.setLayout(grid)
        box.setFixedSize(box.sizeHint())
        return box

    def _lay_out(self) -> None:
        logo_row = QHBoxLayout()
        logo_row.addWidget(self._logo_edit, 1)
        logo_row.addWidget(self._logo_button)
        logo_row.addWidget(self._clear_logo_button)
        text_row = QHBoxLayout()
        text_row.addWidget(self._text_edit, 1)
        text_row.addWidget(self._color_button)
        for edit in (self._logo_edit, self._text_edit):
            edit.setMinimumWidth(200)

        form = QFormLayout()
        form.addRow("Logo:", logo_row)
        form.addRow("", self._logo_scale)
        form.addRow("Text:", text_row)
        form.addRow("", self._text_size)
        form.addRow("", self._opacity)
        form.addRow("Position:", self._anchor_box)
        form.addRow("", self._margin)
        form.addRow("JPEG quality:", self._quality)
        name_row = QHBoxLayout()
        name_row.addWidget(self._name_box, 1)
        name_row.addWidget(QLabel("Start at:"))
        name_row.addWidget(self._start)
        form.addRow("File names:", name_row)
        form.addRow("", self._example)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(form, 1)
        layout.addWidget(self._preview, 0, Qt.AlignmentFlag.AlignTop)

    def _connect(self) -> None:
        self._logo_button.clicked.connect(self._choose_logo)
        self._clear_logo_button.clicked.connect(self._clear_logo)
        self._color_button.clicked.connect(self._choose_color)
        self._text_edit.textChanged.connect(self._on_change)
        self._anchors.idClicked.connect(self._on_change)
        self._quality.valueChanged.connect(self.changed)
        self._name_box.currentTextChanged.connect(self._on_names_changed)
        self._start.valueChanged.connect(self._on_names_changed)
        for slider in (self._logo_scale, self._text_size, self._opacity, self._margin):
            slider.value_changed.connect(self._on_change)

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
        self._on_change()

    def _choose_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._color), self, "Text colour")
        if color.isValid():
            self._color = color.name()
            self._show_color()
            self._on_change()

    def _show_color(self) -> None:
        self._color_button.setText(self._color)
        self._color_button.setStyleSheet(f"background: {self._color}")

    def _on_change(self) -> None:
        self._show_preview()
        self.changed.emit()

    def _show_preview(self) -> None:
        if self._photo is None:
            self._preview.setPixmap(QPixmap())
            self._preview.setText("No preview")
            return
        marked = apply_watermark(self._photo, self.settings(), self._logo)
        self._preview.setPixmap(QPixmap.fromImage(to_qimage(marked)))

    def _on_names_changed(self) -> None:
        self._show_example()
        self.changed.emit()

    def _show_example(self) -> None:
        template = self._name_box.currentText()
        if template_problem(template):
            self._example.setText("")
            return
        source = self._photo_path or _EXAMPLE_SOURCE
        when = self._photo_time or datetime.now()
        stem = render_name(template, source, self._start.value(), self._start.value() + self._count - 1, when)
        self._example.setText(f"Example: {stem}{output_suffix(source)}")
