"""Schat için PySide6 masaüstü giriş noktası."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from desktop.windows.main_window import MainWindow


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Schat")
    app.setOrganizationName("Schat")

    stylesheet = Path(__file__).parent / "styles" / "dark.qss"
    app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
