"""Right pane: the images of one group side by side."""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from ...core.ai.analysis import assess
from ...core.dedupe.grouping import DuplicateGroup
from ..common.thumbnails import ThumbnailLoader
from .image_card import THUMB_SIZE, ImageCard


def _title(group: DuplicateGroup) -> str:
    count = len(group.images)
    if group.kind == "blurry":
        return f"{count} photos much softer than others taken around the same time. Nothing is marked: check them first"
    if group.kind == "exact":
        return f"{count} byte-identical files"
    if group.kind == "burst":
        return f"{count} shots of the same view, taken seconds apart"
    if group.kind == "scene":
        return f"{count} photos of the same scene, taken moments apart (matched by AI)"
    return f"{count} similar images (up to {group.max_distance} of 64 hash bits differ)"


def verdicts(group: DuplicateGroup) -> list[str]:
    """One line of AI feedback per image; all empty unless every image was analysed."""
    if group.kind == "blurry":
        return [f"{ratio:.0%} as sharp as photos taken around it" for ratio in group.ratios]
    if not all(image.analysis for image in group.images):
        return [""] * len(group.images)
    return [
        f"AI score {score:.1f}" + (f" · {', '.join(flaws)}" if flaws else "")
        for score, flaws in assess([image.analysis for image in group.images])
    ]


class _CardScrollArea(QScrollArea):
    """Scrolls sideways with Shift+wheel like Explorer, or with the plain wheel when nothing scrolls vertically."""

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        shift = bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        if delta and (shift or self.verticalScrollBar().maximum() == 0):
            bar = self.horizontalScrollBar()
            # One wheel notch (120 units) moves three scrollbar steps, as vertical scrolling does.
            bar.setValue(bar.value() - round(delta / 120 * 3 * bar.singleStep()))
            event.accept()
        else:
            super().wheelEvent(event)


class GroupView(QWidget):
    remove_toggled = Signal(object, bool)  # Path, marked for removal
    keep_all_requested = Signal()
    compare_requested = Signal()

    def __init__(self, loader: ThumbnailLoader, parent=None) -> None:
        super().__init__(parent)
        self._loader = loader
        self._cards: dict[str, ImageCard] = {}
        loader.loaded.connect(self._on_thumbnail)

        self._title = QLabel()
        self._keep_all = QPushButton("Keep all in this group")
        self._keep_all.clicked.connect(self.keep_all_requested)
        self._compare = QPushButton("Compare closely…")
        self._compare.setToolTip("Zoom in on every photo of this group at once, to check eyes and focus")
        self._compare.clicked.connect(self.compare_requested)
        header = QHBoxLayout()
        header.addWidget(self._title, 1)
        header.addWidget(self._compare)
        header.addWidget(self._keep_all)

        self._scroll = _CardScrollArea()
        self._scroll.horizontalScrollBar().setSingleStep(40)
        self._scroll.setWidgetResizable(True)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self._scroll, 1)
        self.show_group(None, ())

    def show_group(self, group: DuplicateGroup | None, removed: Collection[Path]) -> None:
        self._cards = {}
        self._keep_all.setVisible(group is not None)
        self._compare.setVisible(group is not None)
        if group is None:
            self._title.setText("")
            self._show_placeholder()
        else:
            self._title.setText(_title(group))
            self._show_cards(group, removed)

    def set_removed(self, path: Path, removed: bool) -> None:
        card = self._cards.get(str(path))
        if card:
            card.set_removed(removed)

    def _show_placeholder(self) -> None:
        placeholder = QLabel("Add folders and press Scan. Duplicate groups will appear on the left.")
        placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._scroll.setWidget(placeholder)

    def _show_cards(self, group: DuplicateGroup, removed: Collection[Path]) -> None:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        for image, verdict in zip(group.images, verdicts(group)):
            path = image.file.path
            suggested = image is group.keeper and group.kind != "blurry"
            card = ImageCard(image, suggested=suggested, removed=path in removed, verdict=verdict)
            card.remove_toggled.connect(self.remove_toggled)
            layout.addWidget(card)
            self._cards[str(path)] = card
            self._apply_thumbnail(card)
        self._scroll.setWidget(row)

    def _apply_thumbnail(self, card: ImageCard) -> None:
        pixmap = self._loader.get(card.path, THUMB_SIZE)
        if pixmap is None:
            return
        if pixmap.isNull():
            card.thumbnail.setText("No preview")
        else:
            card.thumbnail.setPixmap(pixmap)

    def _on_thumbnail(self, path: str, size: int) -> None:
        card = self._cards.get(path)
        if size == THUMB_SIZE and card:
            self._apply_thumbnail(card)
