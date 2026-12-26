"""Schat için PySide6 masaüstü giriş noktası."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from desktop.windows.main_window import MainWindow
from desktop.windows.welcome_dialog import WelcomeDialog


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Schat")
    app.setOrganizationName("Schat")
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "assets" / "app_mark.png")))

    settings = QSettings("Schat", "Schat")
    theme_name = settings.value("appearance/theme", "dark")
    if theme_name not in {"dark", "light"}:
        theme_name = "dark"
    stylesheet = Path(__file__).parent / "styles" / f"{theme_name}.qss"
    app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))

    window = MainWindow(theme_name=theme_name)

    if not settings.value("onboarding/welcome_seen", False, type=bool):
        welcome = WelcomeDialog(theme_name=theme_name, parent=window)
        welcome.exec()
        settings.setValue("onboarding/welcome_seen", True)
        if welcome.result_action == "create":
            window._select_page(1)
        elif welcome.result_action == "join":
            window._select_page(2)

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
