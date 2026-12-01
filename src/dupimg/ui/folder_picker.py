"""The list of folders to scan, with buttons to add and remove them."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QListWidget, QPushButton, QVBoxLayout, QWidget


class FolderPicker(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._list = QListWidget()
        self._list.setMaximumHeight(72)
        add = QPushButton("Add folder…")
        add.clicked.connect(self.add_folder)
        remove = QPushButton("Remove")
        remove.clicked.connect(lambda: self._list.takeItem(self._list.currentRow()))

        buttons = QVBoxLayout()
        buttons.addWidget(add)
        buttons.addWidget(remove)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._list, 1)
        layout.addLayout(buttons)

    def folders(self) -> list[str]:
        return [self._list.item(row).text() for row in range(self._list.count())]

    def add_folder(self) -> None:
        """Ask for a folder and add it, unless it is already listed."""
        folder = QFileDialog.getExistingDirectory(self.window(), "Choose a folder to scan")
        if folder and not self._list.findItems(folder, Qt.MatchFlag.MatchExactly):
            self._list.addItem(folder)
