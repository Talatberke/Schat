"""İstek 2: güvenlik durumu sayfası ve anlık RAM günlüğü testleri."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from desktop.services import session_controller as service
from desktop.windows.main_window import MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_security_page_shows_summary_when_idle() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    assert win.sec_encryption_value.text() == "Oturum yok"
    assert win.sec_sas_value.text() == "Oturum yok"
    assert win.sec_members_value.text() == "Oturum yok"
    assert "MQTT/TLS relay" in win.sec_transport_value.text()
    assert win._security_log_empty_label is not None
    assert win._security_log_empty_label.isHidden() is False
    win.close()
    app.processEvents()


def test_security_log_tracks_events_clears_on_close_and_hides_message_content(monkeypatch) -> None:
    monkeypatch.setattr(service.SessionController, "_run", staticmethod(lambda _n, op: op()))
    app = _app()
    win = MainWindow(theme_name="dark")
    ctrl = win.session_controller

    win._on_session_started("ABCDE", True)
    ctrl.log_security_event("sas_approved", "SAS onaylandı (ayse · katılımcı)", "security")
    ctrl._on_room_security_event("key_rotated", "Grup anahtarı döndürüldü (dönem 1)")
    win._on_members_changed(["berke", "ayse"])
    win._add_message("berke", "GIZLI_ICERIK_987654", msg_id="m1", mine=True)

    assert win.security_log_list.count() >= 2
    assert win.sec_rotation_value.text() == "1"
    combined = " ".join(
        win.security_log_list.item(i).text() for i in range(win.security_log_list.count())
    )
    assert "SAS onaylandı" in combined
    assert "Grup anahtarı döndürüldü" in combined
    assert "GIZLI_ICERIK_987654" not in combined

    # Oturum kapanınca günlük ve özet sıfırlanır
    ctrl._reset_security_state()
    win._on_session_stopped()
    assert win.security_log_list.count() == 0
    assert win.sec_rotation_value.text() == "0"
    assert win.sec_encryption_value.text() == "Oturum yok"
    win.close()
    app.processEvents()
