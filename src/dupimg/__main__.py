"""Launch the GUI: python -m dupimg (or check a build: python -m dupimg --self-test REPORT [PHOTOS])"""

from __future__ import annotations

import multiprocessing
import sys
from pathlib import Path


def main() -> None:
    multiprocessing.freeze_support()  # needed for the hashing workers in a frozen .exe

    if sys.argv[1:2] == ["--self-test"]:
        from .selftest import run

        sys.exit(run(*map(Path, sys.argv[2:4])))

    from PySide6.QtWidgets import QApplication

    from .ui.main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
