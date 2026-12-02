"""Compare the photos of one group closely: zoom and pan all of them together."""

from __future__ import annotations

from collections.abc import Collection
from pathlib import Path

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QGraphicsView,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...core.dedupe.grouping import DuplicateGroup
from ..common.thumbnails import ThumbnailLoader

# Longest side the photos are decoded at: enough to see eyes and focus, without decoding every full-size file.
COMPARE_SIZE = 2048
MAX_ZOOM = 16.0  # relative to fitting the whole photo in its pane
_WHEEL_STEP = 1.25  # zoom factor per wheel notch
CLOSE_UP = 4.0


def _columns(count: int) -> int:
    return 1 if count == 1 else 2 if count <= 4 else 3 if count <= 9 else 4


class ZoomView(QGraphicsView):
    """One photo. Reports where it is looking, in fractions of the photo, so others can follow."""

    moved = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._item = QGraphicsPixmapItem()
        self._item.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        scene = QGraphicsScene(self)
        scene.addItem(self._item)
        self.setScene(scene)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setMinimumSize(200, 150)
        self.zoom = 1.0
        self._centre = QPointF(0.5, 0.5)
        self._following = False
        self.horizontalScrollBar().valueChanged.connect(self._on_scrolled)
        self.verticalScrollBar().valueChanged.connect(self._on_scrolled)

    def set_pixmap(self, pixmap: QPixmap) -> None:
        self._item.setPixmap(pixmap)
        self.setSceneRect(self._item.boundingRect())
        self.follow(self.zoom, self._centre)

    def has_pixmap(self) -> bool:
        return not self._item.pixmap().isNull()

    def centre(self) -> QPointF:
        """The point in the middle of the pane, as fractions of the photo's width and height."""
        return self._centre

    def follow(self, zoom: float, centre: QPointF) -> None:
        """Show the photo at `zoom` (1 = whole photo fits), centred on `centre` (fractions of the photo)."""
        self.zoom = min(max(zoom, 1.0), MAX_ZOOM)
        self._centre = QPointF(centre)
        size = self._item.pixmap().size()
        if size.isEmpty():
            return
        self._following = True
        try:
            fit = min(self.viewport().width() / size.width(), self.viewport().height() / size.height())
            self.resetTransform()
            self.scale(fit * self.zoom, fit * self.zoom)
            self.centerOn(centre.x() * size.width(), centre.y() * size.height())
        finally:
            self._following = False

    def wheelEvent(self, event) -> None:
        steps = event.angleDelta().y() / 120
        if not steps or not self.has_pixmap():
            return
        zoom = min(max(self.zoom * _WHEEL_STEP**steps, 1.0), MAX_ZOOM)
        if zoom != self.zoom:
            self.scale(zoom / self.zoom, zoom / self.zoom)  # keeps the point under the mouse still
            self.zoom = zoom
            self._remember_centre()
            self.moved.emit()
        event.accept()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.follow(self.zoom, self._centre)

    def _on_scrolled(self) -> None:
        if not self._following and self.has_pixmap():
            self._remember_centre()
            self.moved.emit()

    def _remember_centre(self) -> None:
        size = self._item.pixmap().size()
        middle = self.mapToScene(self.viewport().rect().center())
        self._centre = QPointF(middle.x() / size.width(), middle.y() / size.height())


class ComparePane(QWidget):
    remove_toggled = Signal(object, bool)  # Path, marked for removal

    def __init__(self, path: Path, removed: bool, note: str, parent=None) -> None:
        super().__init__(parent)
        self.path = path
        self.view = ZoomView()
        self.remove_box = QCheckBox("Remove")
        self.set_removed(removed)
        self.remove_box.clicked.connect(lambda checked: self.remove_toggled.emit(self.path, checked))
        name = QLabel(f"<b>{path.name}</b>" + (f" · {note}" if note else ""))
        name.setToolTip(str(path))

        header = QHBoxLayout()
        header.addWidget(name, 1)
        header.addWidget(self.remove_box)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(header)
        layout.addWidget(self.view, 1)

    def set_removed(self, removed: bool) -> None:
        self.remove_box.setChecked(removed)


class CompareDialog(QDialog):
    """Every photo of a group in a grid. Zooming or panning one moves the others the same way."""

    remove_toggled = Signal(object, bool)  # Path, marked for removal

    def __init__(self, group: DuplicateGroup, removed: Collection[Path], notes: list[str] | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Compare {len(group.images)} photos")
        self.setModal(True)
        self.resize(1400, 900)
        self._loader = ThumbnailLoader(self)  # its own: these previews are large, so they are not kept afterwards
        self._loader.loaded.connect(self._on_loaded)
        self._syncing = False

        notes = notes or [""] * len(group.images)
        self.panes: dict[str, ComparePane] = {}
        grid = QGridLayout()
        columns = _columns(len(group.images))
        for index, (image, note) in enumerate(zip(group.images, notes)):
            pane = ComparePane(image.file.path, image.file.path in removed, note)
            pane.remove_toggled.connect(self.remove_toggled)
            pane.view.moved.connect(lambda view=pane.view: self._follow(view))
            grid.addWidget(pane, index // columns, index % columns)
            self.panes[str(image.file.path)] = pane
            self._show_if_loaded(image.file.path)

        fit = QPushButton("Fit")
        fit.clicked.connect(lambda: self.show_everywhere(1.0, QPointF(0.5, 0.5)))
        close_up = QPushButton("Close-up")
        close_up.setToolTip("Zoom in on the same spot in every photo")
        close_up.clicked.connect(self._close_up)
        hint = QLabel("Scroll to zoom, drag to move. Every photo follows.")
        hint.setStyleSheet("color: gray;")
        buttons = QHBoxLayout()
        buttons.addWidget(hint, 1)
        buttons.addWidget(fit)
        buttons.addWidget(close_up)

        layout = QVBoxLayout(self)
        layout.addLayout(grid, 1)
        layout.addLayout(buttons)

    def set_removed(self, path: Path, removed: bool) -> None:
        pane = self.panes.get(str(path))
        if pane:
            pane.set_removed(removed)

    def show_everywhere(self, zoom: float, centre: QPointF) -> None:
        self._syncing = True
        try:
            for pane in self.panes.values():
                pane.view.follow(zoom, centre)
        finally:
            self._syncing = False

    def done(self, result: int) -> None:
        self._loader.shutdown()
        super().done(result)

    def _close_up(self) -> None:
        """Zoom in on the same spot in every photo; each press goes closer."""
        leader = next(iter(self.panes.values())).view
        self.show_everywhere(min(max(leader.zoom * 2, CLOSE_UP), MAX_ZOOM), leader.centre())

    def _follow(self, leader: ZoomView) -> None:
        if self._syncing:
            return
        self._syncing = True
        try:
            for pane in self.panes.values():
                if pane.view is not leader:
                    pane.view.follow(leader.zoom, leader.centre())
        finally:
            self._syncing = False

    def _show_if_loaded(self, path: Path | str) -> None:
        pixmap = self._loader.get(path, COMPARE_SIZE)
        pane = self.panes.get(str(path))
        if pixmap is None or pane is None:
            return
        if pixmap.isNull():
            pane.view.scene().addText("No preview")
        else:
            pane.view.set_pixmap(pixmap)
            leader = next((other.view for other in self.panes.values() if other.view.has_pixmap() and other is not pane), None)
            if leader:
                pane.view.follow(leader.zoom, leader.centre())

    def _on_loaded(self, path: str, size: int) -> None:
        if size == COMPARE_SIZE:
            self._show_if_loaded(path)
