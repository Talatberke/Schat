"""İstek 1: Hakkında sayfası sürüm, çalışma özeti ve GitHub bağlantısı testleri."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from desktop import APP_VERSION
from desktop.windows.main_window import GITHUB_REPO_URL, MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_about_page_has_version_links_and_fits_compact_window() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    win._select_page(4)
    win.resize(820, 560)
    win.show()
    app.processEvents()

    assert APP_VERSION in win.about_version_badge.text()
    assert GITHUB_REPO_URL in win.github_link.text()
    assert win.github_link.openExternalLinks() is True
    assert win.github_link.accessibleName() == "GitHub deposu bağlantısı"
    assert win.releases_link.openExternalLinks() is True
    win.close()
    app.processEvents()
