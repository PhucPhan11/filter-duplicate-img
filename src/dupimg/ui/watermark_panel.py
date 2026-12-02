"""Watermark settings (a logo and a text mark, each switchable) with a live preview of one photo."""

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
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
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
    settings_problem,
    taken_or_modified,
    template_problem,
)
from .scan_settings import LabeledSlider
from .thumbnails import to_qimage

PREVIEW_SIZE = 420
NAME_PRESETS = ("{name}", "{name}_wm", "{date}_{n}", "{folder}_{n}", "{date}_{time}_{name}")
_EXAMPLE_SOURCE = Path("Photos/IMG_1234.jpg")  # shown when no image is previewed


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


def _percent_slider(limits, fraction: float, label: str, tooltip: str, scale: int = 100) -> LabeledSlider:
    """A slider for a fraction, shown as a percentage."""
    digits = 1 if scale > 100 else 0
    return LabeledSlider(
        limits, round(fraction * scale), lambda v: f"{label}: {v * 100 / scale:.{digits}f}%", tooltip
    )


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

        # Logo watermark
        self._logo_box = QGroupBox("Logo watermark")
        self._logo_box.setCheckable(True)
        self._logo_box.setChecked(settings.use_logo)
        self._logo_edit = QLineEdit(settings.logo_path or "")
        self._logo_edit.setPlaceholderText("No logo chosen")
        self._logo_edit.setReadOnly(True)
        self._logo_button = QPushButton("Choose logo…")
        self._clear_logo_button = QPushButton("Clear")
        self._logo_scale = _percent_slider((2, 60), settings.logo_scale, "Size", "Logo size, relative to the photo.")
        self._logo_opacity = _percent_slider((5, 100), settings.logo_opacity, "Opacity", "How strongly the logo shows.")
        self._logo_margin = _percent_slider((0, 20), settings.logo_margin, "Margin", "Distance from the photo's edge.")
        self._logo_anchor = AnchorPicker(settings.logo_anchor)

        # Text watermark
        self._text_box = QGroupBox("Text watermark")
        self._text_box.setCheckable(True)
        self._text_box.setChecked(settings.use_text)
        self._text_edit = QLineEdit(settings.text)
        self._text_edit.setPlaceholderText("e.g. © Your Name 2026")
        self._color_button = QPushButton()
        self._text_size = _percent_slider((5, 150), settings.text_size, "Size", "Text height.", scale=1000)
        self._text_opacity = _percent_slider((5, 100), settings.text_opacity, "Opacity", "How strongly the text shows.")
        self._text_margin = _percent_slider((0, 20), settings.text_margin, "Margin", "Distance from the photo's edge.")
        self._text_anchor = AnchorPicker(settings.text_anchor)

        # The copies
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
            use_logo=self._logo_box.isChecked(),
            logo_path=self._logo_edit.text() or None,
            logo_scale=self._logo_scale.value() / 100,
            logo_opacity=self._logo_opacity.value() / 100,
            logo_anchor=self._logo_anchor.value(),
            logo_margin=self._logo_margin.value() / 100,
            use_text=self._text_box.isChecked(),
            text=self._text_edit.text(),
            text_size=self._text_size.value() / 1000,
            text_color=self._color,
            text_opacity=self._text_opacity.value() / 100,
            text_anchor=self._text_anchor.value(),
            text_margin=self._text_margin.value() / 100,
            jpeg_quality=self._quality.value(),
            name_template=self._name_box.currentText(),
            sequence_start=self._start.value(),
        )

    def problem(self) -> str:
        """Why these settings cannot be used yet, or "" if they can."""
        settings = self.settings()
        if settings.use_logo and self._logo_error:
            return self._logo_error
        return settings_problem(settings) or template_problem(settings.name_template)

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

    def _lay_out(self) -> None:
        logo_row = QHBoxLayout()
        logo_row.addWidget(self._logo_edit, 1)
        logo_row.addWidget(self._logo_button)
        logo_row.addWidget(self._clear_logo_button)
        self._fill_section(self._logo_box, logo_row, (self._logo_scale, self._logo_opacity, self._logo_margin),
                           self._logo_anchor)  # fmt: skip

        text_row = QHBoxLayout()
        text_row.addWidget(self._text_edit, 1)
        text_row.addWidget(self._color_button)
        self._fill_section(self._text_box, text_row, (self._text_size, self._text_opacity, self._text_margin),
                           self._text_anchor)  # fmt: skip

        name_row = QHBoxLayout()
        name_row.addWidget(self._name_box, 1)
        name_row.addWidget(QLabel("Start at:"))
        name_row.addWidget(self._start)
        output = QFormLayout()
        output.addRow("JPEG quality:", self._quality)
        output.addRow("File names:", name_row)
        output.addRow("", self._example)

        form = QWidget()
        column = QVBoxLayout(form)
        column.setContentsMargins(0, 0, 8, 0)
        column.addWidget(self._logo_box)
        column.addWidget(self._text_box)
        column.addLayout(output)
        column.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(form)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(form.sizeHint().width() + 16)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll, 1)
        layout.addWidget(self._preview, 0, Qt.AlignmentFlag.AlignTop)

    @staticmethod
    def _fill_section(box: QGroupBox, first_row: QHBoxLayout, sliders, anchor: AnchorPicker) -> None:
        """A section: its first row across the top, sliders on the left, the position grid on the right."""
        grid = QGridLayout(box)
        grid.addLayout(first_row, 0, 0, 1, 2)
        for row, slider in enumerate(sliders, start=1):
            grid.addWidget(slider, row, 0)
        position = QVBoxLayout()
        position.addWidget(QLabel("Position:"))
        position.addWidget(anchor)
        position.addStretch(1)
        grid.addLayout(position, 1, 1, len(sliders), 1)
        grid.setColumnStretch(0, 1)

    def _connect(self) -> None:
        self._logo_button.clicked.connect(self._choose_logo)
        self._clear_logo_button.clicked.connect(self._clear_logo)
        self._color_button.clicked.connect(self._choose_color)
        self._text_edit.textChanged.connect(self._on_change)
        for box in (self._logo_box, self._text_box):
            box.toggled.connect(self._on_change)
        for anchor in (self._logo_anchor, self._text_anchor):
            anchor.changed.connect(self._on_change)
        for slider in (self._logo_scale, self._logo_opacity, self._logo_margin,
                       self._text_size, self._text_opacity, self._text_margin):  # fmt: skip
            slider.value_changed.connect(self._on_change)
        self._quality.valueChanged.connect(self.changed)
        self._name_box.currentTextChanged.connect(self._on_names_changed)
        self._start.valueChanged.connect(self._on_names_changed)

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
