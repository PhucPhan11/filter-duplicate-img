"""The message boxes the main window shows."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from PySide6.QtWidgets import QDialog, QMessageBox, QWidget

from ..core.actions import TrashResult
from ..core.ai import models
from ..core.scanner import Skipped
from ..core.watermark import ExportResult, WatermarkSettings
from ..util import human_size, plural


def confirm_model_download(parent: QWidget, missing: list[models.Model]) -> bool:
    answer = QMessageBox.question(
        parent,
        "Download AI models",
        f"AI analysis needs {human_size(sum(model.size for model in missing))} of model files, downloaded once"
        f" to {models.models_dir()}.\n\nPhotos are analysed on this computer and never uploaded.",
        QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
    )
    return answer == QMessageBox.StandardButton.Ok


def confirm_removal(parent: QWidget, count: int, size: int) -> bool:
    answer = QMessageBox.question(
        parent,
        "Move to Recycle Bin",
        f"Move {plural(count, 'file')} ({human_size(size)}) to the Recycle Bin?\n\n"
        "You can restore them from the Recycle Bin afterwards.",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
        QMessageBox.StandardButton.Cancel,
    )
    return answer == QMessageBox.StandardButton.Yes


def show_scan_error(parent: QWidget, message: str) -> None:
    QMessageBox.critical(parent, "Scan failed", message)


def show_skipped(parent: QWidget, skipped: Skipped) -> None:
    text = f"{plural(len(skipped), 'file')} could not be read and left out of the scan."
    _show_file_list(parent, QMessageBox.Icon.Information, "Skipped files", text, skipped)


def show_failed_removals(parent: QWidget, result: TrashResult) -> None:
    text = (
        f"{len(result.trashed)} files were moved to the Recycle Bin.\n"
        f"{len(result.failed)} files were left where they are."
    )
    _show_file_list(parent, QMessageBox.Icon.Warning, "Some files were not moved", text, result.failed)


def ask_watermark_export(
    parent: QWidget, preview_path: Path | None, settings: WatermarkSettings, out_dir: Path | None
) -> tuple[WatermarkSettings, Path] | None:
    """Ask how to watermark and where to save. None if the user cancels."""
    from .watermark_dialog import WatermarkDialog  # not at import time: it pulls in the preview code

    dialog = WatermarkDialog(settings, out_dir, preview_path, parent)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return dialog.settings(), dialog.output_dir()


def show_export_error(parent: QWidget, message: str) -> None:
    QMessageBox.critical(parent, "Export failed", message)


def show_failed_exports(parent: QWidget, result: ExportResult) -> None:
    text = (
        f"{plural(len(result.written), 'photo')} exported.\n"
        f"{plural(len(result.failed), 'photo')} could not be exported."
    )
    _show_file_list(parent, QMessageBox.Icon.Warning, "Some photos were not exported", text, result.failed)


def _show_file_list(
    parent: QWidget, icon: QMessageBox.Icon, title: str, text: str, files: Iterable[tuple[Path, str]]
) -> None:
    """Show a message whose details list each file with its reason."""
    box = QMessageBox(icon, title, text, parent=parent)
    box.setDetailedText("\n".join(f"{path}\n    {reason}" for path, reason in files))
    box.exec()
