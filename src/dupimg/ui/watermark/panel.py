"""Watermark settings (a logo and a text mark, each switchable) with a live preview of one photo."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PIL import Image
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLayout,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...core.imaging.decode import load_upright
from ...core.watermark.naming import (
    NAME_TOKENS,
    output_suffix,
    render_name,
    taken_or_modified,
    template_problem,
)
from ...core.watermark.presets import LOGO_EXTENSIONS, LogoPreset, presets, remove_preset, save_preset
from ...core.watermark.render import apply_watermark, load_logo
from ...core.watermark.settings import WatermarkSettings, settings_problem
from ..common import dialogs
from ..common.thumbnails import to_qimage
from ..common.widgets import LabeledSlider
from .anchor_picker import AnchorPicker

PREVIEW_SIZE = 420
NAME_PRESETS = ("{name}", "{name}_wm", "{date}_{n}", "{folder}_{n}", "{date}_{time}_{name}")
_EXAMPLE_SOURCE = Path("Photos/IMG_1234.jpg")  # shown when no image is previewed
_LOGO_FILTER = "Images ({})".format(" ".join(f"*{ext}" for ext in LOGO_EXTENSIONS))
_LOGO_ICON = 24


def _percent_slider(limits, fraction: float, label: str, tooltip: str, scale: int = 100) -> LabeledSlider:
    """A slider for a fraction, shown as a percentage."""
    digits = 1 if scale > 100 else 0
    return LabeledSlider(
        limits, round(fraction * scale), lambda v: f"{label}: {v * 100 / scale:.{digits}f}%", tooltip
    )


class LogoPicker(QComboBox):
    """The logo presets, plus the chosen file when it is not one of them."""

    def __init__(self, logo_path: str | None, parent=None) -> None:
        super().__init__(parent)
        self._presets: dict[str, LogoPreset] = {}
        self.setPlaceholderText("No logo chosen")
        self.setIconSize(QSize(_LOGO_ICON, _LOGO_ICON))
        # A long file name must not widen the whole form.
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)
        self.show_logo(logo_path)

    def logo_path(self) -> str | None:
        return self.currentData()

    def preset(self) -> LogoPreset | None:
        """The chosen preset, or None if the logo is an ordinary file or there is none."""
        return self._presets.get(self.currentData())

    def show_logo(self, logo_path: str | None) -> None:
        """List the presets as they are now and choose this logo. `currentIndexChanged` is not emitted."""
        self._presets = {preset.logo_path: preset for preset in presets()}
        blocked = self.blockSignals(True)
        self.clear()
        for path, preset in self._presets.items():
            self._add(preset.name, path, "Comes with the app" if preset.built_in else path)
        if logo_path:
            logo_path = str(Path(logo_path))  # the file dialog uses forward slashes, presets do not
            if logo_path not in self._presets:
                self._add(Path(logo_path).name, logo_path, logo_path)
        self.setCurrentIndex(self.findData(logo_path) if logo_path else -1)
        self.blockSignals(blocked)

    def _add(self, name: str, path: str, tooltip: str) -> None:
        self.addItem(name, path)
        self.setItemData(self.count() - 1, tooltip, Qt.ItemDataRole.ToolTipRole)

    def showPopup(self) -> None:
        self._load_icons()  # only now: reading a large logo takes a moment
        super().showPopup()

    def _load_icons(self) -> None:
        for index in range(self.count()):
            if self.itemIcon(index).isNull():
                try:
                    logo = load_logo(self.itemData(index))
                except Exception:  # an unreadable logo is reported when it is chosen
                    continue
                logo.thumbnail((_LOGO_ICON, _LOGO_ICON))
                self.setItemIcon(index, QIcon(QPixmap.fromImage(to_qimage(logo))))

    def wheelEvent(self, event) -> None:
        event.ignore()  # scrolling the form must not change the logo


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
        self._logo_picker = LogoPicker(settings.logo_path)
        self._logo_button = QPushButton("Choose logo…")
        self._clear_logo_button = QPushButton("Clear")
        self._save_preset_button = QPushButton("Save as preset")
        self._save_preset_button.setToolTip("Keep a copy of this logo in the list.")
        self._remove_preset_button = QPushButton("Remove preset")
        self._remove_preset_button.setToolTip("Move the app's copy of this logo to the Recycle Bin.")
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
            logo_path=self._logo_picker.logo_path(),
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
        logo_row.addWidget(self._logo_picker, 1)
        logo_row.addWidget(self._logo_button)
        logo_row.addWidget(self._clear_logo_button)
        preset_row = QHBoxLayout()
        preset_row.addStretch(1)
        preset_row.addWidget(self._save_preset_button)
        preset_row.addWidget(self._remove_preset_button)
        logo_rows = QVBoxLayout()
        logo_rows.addLayout(logo_row)
        logo_rows.addLayout(preset_row)
        self._fill_section(self._logo_box, logo_rows, (self._logo_scale, self._logo_opacity, self._logo_margin),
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
    def _fill_section(box: QGroupBox, first_row: QLayout, sliders, anchor: AnchorPicker) -> None:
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
        self._logo_picker.currentIndexChanged.connect(self._reload_logo)
        self._logo_button.clicked.connect(self._choose_logo)
        self._clear_logo_button.clicked.connect(self._clear_logo)
        self._save_preset_button.clicked.connect(self._save_preset)
        self._remove_preset_button.clicked.connect(self._remove_preset)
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
        start = "" if self._logo_picker.preset() else self._logo_picker.logo_path() or ""
        path, _filter = QFileDialog.getOpenFileName(self, "Choose a logo", start, _LOGO_FILTER)
        if path:
            self._set_logo(path)

    def _clear_logo(self) -> None:
        self._set_logo(None)

    def _save_preset(self) -> None:
        try:
            preset = save_preset(self._logo_picker.logo_path())
        except OSError as exc:
            dialogs.show_preset_error(self, f"The logo could not be saved as a preset.\n\n{exc}")
        else:
            self._set_logo(preset.logo_path)

    def _remove_preset(self) -> None:
        try:
            remove_preset(self._logo_picker.preset())
        except Exception as exc:  # send2trash raises platform-specific errors
            dialogs.show_preset_error(self, f"The preset could not be removed.\n\n{exc}")
        else:
            self._set_logo(None)

    def _set_logo(self, logo_path: str | None) -> None:
        self._logo_picker.show_logo(logo_path)
        self._reload_logo()

    def _reload_logo(self) -> None:
        self._logo, self._logo_error = None, ""
        if path := self._logo_picker.logo_path():
            try:
                self._logo = load_logo(path)
            except Exception as exc:
                self._logo_error = f"The logo can't be read: {exc}"
        preset = self._logo_picker.preset()
        self._save_preset_button.setEnabled(self._logo is not None and preset is None)
        self._remove_preset_button.setEnabled(preset is not None and not preset.built_in)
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
