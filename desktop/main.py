"""Schat için PySide6 masaüstü giriş noktası."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from desktop.services.font_service import DEFAULT_FONT_FAMILY, FontService
from desktop.windows.main_window import MainWindow
from desktop.windows.welcome_dialog import WelcomeDialog


def build_appearance_stylesheet(theme_name: str, font_family: str, font_size: int) -> str:
    stylesheet = Path(__file__).parent / "styles" / f"{theme_name}.qss"
    base_qss = stylesheet.read_text(encoding="utf-8")
    safe_size = max(12, min(18, int(font_size)))
    safe_family = (font_family or DEFAULT_FONT_FAMILY).replace('"', "").strip() or DEFAULT_FONT_FAMILY
    override = (
        f'\nQWidget {{ font-family: "{safe_family}", "Segoe UI"; font-size: {safe_size}px; }}\n'
    )
    return base_qss + override


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Schat")
    app.setOrganizationName("Schat")
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "assets" / "app_mark.png")))

    settings = QSettings("Schat", "Schat")
    theme_name = settings.value("appearance/theme", "dark")
    if theme_name not in {"dark", "light"}:
        theme_name = "dark"
    font_size = settings.value("appearance/font_size", 14, type=int)
    saved_family = str(settings.value("appearance/font_family", DEFAULT_FONT_FAMILY) or DEFAULT_FONT_FAMILY)
    font_service = FontService()
    loaded_family = font_service.load_family(saved_family)
    app.setStyleSheet(build_appearance_stylesheet(theme_name, loaded_family, font_size))

    window = MainWindow(theme_name=theme_name, font_service=font_service)

    if not settings.value("onboarding/welcome_seen", False, type=bool):
        welcome = WelcomeDialog(theme_name=theme_name, parent=window)
        welcome.exec()
        settings.setValue("onboarding/welcome_seen", True)
        window._select_page(0)
        if welcome.result_action == "create":
            window.create_nickname.setFocus()
        elif welcome.result_action == "join":
            window.join_code.setFocus()

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(run())
