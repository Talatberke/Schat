"""Karşılama, ayarlar, bağlantı durumu ve paketleme doğrulamaları."""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QCheckBox, QGroupBox, QLabel

from desktop.services import session_controller as service
from desktop.windows.main_window import MainWindow
from desktop.windows.welcome_dialog import WelcomeDialog
from secretchat import signaling


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_connection_state_machine_reports_all_states() -> None:
    states: list[str] = []
    channel = signaling.SignalingChannel(state_cb=lambda state, _detail: states.append(state),
                                         reconnect=False)
    try:
        channel._set_state(signaling.STATE_CONNECTING, "test:8883")
        channel._broker = ("test:8883", 8883, True)
        channel._set_state(signaling.STATE_CONNECTED, "test:8883")
        channel._on_disconnect(object(), None, None, None)
        assert states == ["connecting", "connected", "disconnected"]
        assert channel.state == signaling.STATE_DISCONNECTED
        assert channel.connected is False
    finally:
        channel.stop()


def test_unexpected_disconnect_triggers_reconnecting_state(monkeypatch) -> None:
    import threading

    seen = threading.Event()
    states: list[str] = []

    def on_state(state: str, _detail: str) -> None:
        states.append(state)
        if state == signaling.STATE_RECONNECTING:
            seen.set()

    channel = signaling.SignalingChannel(
        state_cb=on_state,
        reconnect=True,
        backoff=(0.0,),
    )
    monkeypatch.setattr(channel, "_try_connect", lambda *_a, **_k: False)
    try:
        client = object()
        channel._client = client
        channel._broker = ("broker.example", 8883, True)
        channel.connected = True
        channel._on_disconnect(client, None, None, None)
        assert seen.wait(timeout=2.0)
        assert signaling.STATE_RECONNECTING in states
        assert channel._reconnect_thread is not None
    finally:
        channel.stop()


def test_connection_detail_comes_from_core_state() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    win._on_connection_state_changed("reconnecting", "yeniden denenecek (2 sn)")
    assert "Yeniden bağlanıyor" in win.connection_detail.text()
    assert "çekirdek" in win.connection_detail.text()
    win._on_transport_changed("p2p")
    assert "P2P" in win.connection_detail.text()
    win._on_transport_changed("relay")
    assert "MQTT/TLS relay" in win.connection_detail.text()
    win.close()
    app.processEvents()


def test_settings_groups_notification_and_privacy_options(tmp_path: Path) -> None:
    from PySide6.QtCore import QSettings

    app = _app()
    win = MainWindow(theme_name="dark")
    win.settings = QSettings(str(tmp_path / "schat.ini"), QSettings.Format.IniFormat)
    settings_page = win.pages.widget(3)
    groups = settings_page.findChildren(QGroupBox)
    assert {g.title() for g in groups} == {"Görünüm", "Bildirimler", "Gizlilik"}
    checkboxes = settings_page.findChildren(QCheckBox)
    assert len(checkboxes) == 2
    checkboxes[0].setChecked(False)
    assert win.settings.value("notifications/enabled", type=bool) is False
    checkboxes[1].setChecked(False)
    assert win.settings.value("notifications/hide_preview", type=bool) is False
    checkboxes[0].setChecked(True)
    checkboxes[1].setChecked(True)
    assert win.settings.value("notifications/enabled", type=bool) is True
    assert win.settings.value("notifications/hide_preview", type=bool) is True
    win.close()
    app.processEvents()


def test_welcome_dialog_offers_privacy_summary_and_actions() -> None:
    app = _app()
    dialog = WelcomeDialog(theme_name="dark")
    assert "Hoş geldiniz" in dialog.windowTitle()
    assert dialog.result_action == "start"
    joined = " ".join(w.text() for w in dialog.findChildren(QLabel))
    assert "hesapsız" in joined.lower()
    assert "SAS" in joined
    assert "kalıcı" not in joined or "tutmaz" in joined
    dialog._choose("create")
    assert dialog.result_action == "create"
    dialog.close()
    app.processEvents()


def test_duplicate_message_id_is_shown_once() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    win._on_message_received("alice", "merhaba", False, "m-42")
    win._on_message_received("alice", "merhaba", False, "m-42")
    assert win.chat_history.count() == 1
    win.close()
    app.processEvents()


def test_real_ico_and_icns_assets() -> None:
    assets = Path(__file__).parents[1] / "desktop" / "assets"
    assert (assets / "schat.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
    assert (assets / "schat.icns").read_bytes()[:4] == b"icns"


def test_controller_exposes_status_read_api(monkeypatch) -> None:
    monkeypatch.setattr(service.SessionController, "_run", staticmethod(lambda _n, op: op()))

    class FakeRoom:
        room_code = "ABCDE"
        transport = "relay"
        channel = signaling.SignalingChannel(reconnect=False)

    controller = service.SessionController()
    controller._room = FakeRoom()
    controller._room.channel._set_state(signaling.STATE_CONNECTED, "broker:8883")
    try:
        status = controller.get_status()
        assert status["connection_state"] == "connected"
        assert status["transport"] == "relay"
        assert status["room_code"] == "ABCDE"
    finally:
        controller._room.channel.stop()
