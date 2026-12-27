"""İstek 4: ToggleSwitch, yazı tipi boyutu ve Google Fonts servisi testleri."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from desktop.services.font_service import FontService
from desktop.widgets.toggle_switch import ToggleSwitch
from desktop.windows.main_window import MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_toggle_switch_states_and_accessibility_in_both_themes() -> None:
    app = _app()
    switch = ToggleSwitch("Bildirimler")
    for theme in ("dark", "light"):
        switch.set_theme(theme)
        switch.setChecked(False)
        assert switch.accessibleDescription() == "Kapalı"
        switch.setChecked(True)
        assert switch.accessibleDescription() == "Açık"
        switch.repaint()
    app.processEvents()


def test_font_service_catalog_download_and_offline_fallback(tmp_path: Path) -> None:
    fake_css = b'@font-face { src: url(https://fonts.gstatic.com/s/inter/inter-regular.ttf); }'
    fake_ttf = b"OTTO" + b"\x00" * 128

    def fake_get(url: str, _headers: dict[str, str], _timeout: float) -> bytes:
        if "metadata/fonts" in url:
            payload = {
                "familyMetadataList": [
                    {"family": "Inter"},
                    {"family": "Roboto"},
                ]
            }
            return (")]}'\n" + json.dumps(payload)).encode("utf-8")
        if "css2" in url:
            return fake_css
        if url.endswith(".ttf"):
            return fake_ttf
        raise RuntimeError("unexpected url")

    service = FontService(cache_dir=tmp_path / "fonts", http_get=fake_get)
    catalog = service.list_catalog(fetch_remote=True)
    assert catalog == ["Inter", "Roboto"]

    # Çevrimdışı durumda önbellekteki katalog döner
    offline_service = FontService(
        cache_dir=tmp_path / "fonts",
        http_get=lambda *_a, **_k: (_ for _ in ()).throw(OSError("offline")),
    )
    assert offline_service.list_catalog(fetch_remote=True) == ["Inter", "Roboto"]

    saved = service.download_family("Inter")
    assert len(saved) == 1
    assert saved[0].exists()
    assert "Inter" in service.cached_families()

    with pytest.raises(RuntimeError) as exc_info:
        offline_service.download_family("MissingFont")
    assert "Yazı tipi indirilemedi" in str(exc_info.value)


def test_font_size_persists_in_settings(tmp_path: Path) -> None:
    from PySide6.QtCore import QSettings

    app = _app()
    win = MainWindow(theme_name="dark")
    win.settings = QSettings(str(tmp_path / "schat.ini"), QSettings.Format.IniFormat)
    idx = win.font_size_combo.findData(16)
    assert idx >= 0
    win.font_size_combo.setCurrentIndex(idx)
    assert win.font_size == 16
    assert win.settings.value("appearance/font_size", type=int) == 16
    assert "font-size: 16px" in app.styleSheet()
    win.close()
    app.processEvents()
