"""Aşama 6: yerleşim, DPI, sınır ve oturum temizliği otomatik testleri."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFrame

from desktop.services import session_controller as service
from desktop.windows.main_window import MainWindow
from secretchat import config, media


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_sidebar_fits_across_window_sizes() -> None:
    app = _app()
    root = Path(__file__).parents[1]
    for theme in ("dark", "light"):
        qss = root / "desktop" / "styles" / f"{theme}.qss"
        app.setStyleSheet(qss.read_text(encoding="utf-8"))
        win = MainWindow(theme_name=theme)
        sidebar = win.findChild(QFrame, "sidebar")
        assert sidebar is not None
        for width, height in ((820, 560), (1180, 760), (1920, 1080)):
            win.resize(width, height)
            win.show()
            app.processEvents()
            assert sidebar.sizeHint().height() <= sidebar.height(), (
                f"{theme} {width}x{height}: hint={sidebar.sizeHint().height()} > actual={sidebar.height()}"
            )
        win.close()


def test_message_input_enforces_max_length() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    assert win.message_input.maxLength() == config.MAX_MESSAGE_LENGTH
    win.message_input.setText("a" * (config.MAX_MESSAGE_LENGTH + 250))
    assert len(win.message_input.text()) == config.MAX_MESSAGE_LENGTH
    win.close()
    app.processEvents()


def test_session_close_clears_ephemeral_ui_state() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    win._on_session_started("ABCDE", True)
    win._on_members_changed(["berke", "misafir"])
    win._add_message("berke", "Merhaba şğıüöç 🔒", msg_id="m1", mine=True)
    assert win.session_views.currentIndex() == 1
    assert win.chat_history.count() == 1
    assert win.message_records

    win._on_session_stopped()
    assert win.session_views.currentIndex() == 0
    assert win.chat_history.count() == 0
    assert win.message_records == {}
    assert win.message_input.text() == ""
    assert win.room_code_label.text() == "Oda kodu bekleniyor"
    assert win.members_label.text() == "Henüz katılımcı yok"
    win.close()
    app.processEvents()


def test_invalid_room_code_and_oversized_image_give_safe_errors(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(service.SessionController, "_run", staticmethod(lambda _n, op: op()))
    controller = service.SessionController()
    statuses: list[str] = []
    controller.status_changed.connect(statuses.append)

    controller.join_room("12", "berke")
    assert controller.room is None
    assert statuses

    big = tmp_path / "cok_buyuk.png"
    big.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * (config.IMAGE_MAX_RAW_BYTES + 1024))
    try:
        media.prepare_image(str(big))
        raise AssertionError("8 MB üstü görsel reddedilmeli")
    except ValueError as exc:
        assert str(tmp_path) not in str(exc)
