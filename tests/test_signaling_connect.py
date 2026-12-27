"""SignalingChannel broker geçişi ve bağlantı durumu testleri."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from desktop.windows.main_window import MainWindow
from secretchat import signaling


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


class _FakeMqttClient:
    def __init__(self, should_connect: bool, on_connect_cb, on_disconnect_cb) -> None:
        self.should_connect = should_connect
        self.on_connect = on_connect_cb
        self.on_disconnect = on_disconnect_cb

    def username_pw_set(self, *_args) -> None:
        pass

    def tls_set_context(self, _ctx) -> None:
        pass

    def tls_insecure_set(self, _flag: bool) -> None:
        pass

    def connect(self, _host: str, _port: int, keepalive: int = 30) -> None:
        pass

    def loop_start(self) -> None:
        if self.should_connect and self.on_connect:
            self.on_connect(self, None, None, 0)

    def loop_stop(self) -> None:
        pass

    def disconnect(self) -> None:
        if self.on_disconnect:
            self.on_disconnect(self, None, None, 0)


def test_failover_does_not_emit_disconnected(monkeypatch) -> None:
    states: list[tuple[str, str]] = []
    channel = signaling.SignalingChannel(
        state_cb=lambda state, detail: states.append((state, detail)),
        reconnect=False,
    )
    channel.broker_index = 0
    monkeypatch.setattr(
        signaling,
        "BROKERS",
        [
            ("first.invalid", 8883, False),
            ("second.valid", 8883, False),
        ],
    )
    attempts = {"count": 0}

    def fake_make_client():
        attempts["count"] += 1
        should_connect = attempts["count"] == 2
        return _FakeMqttClient(
            should_connect=should_connect,
            on_connect_cb=channel._on_connect,
            on_disconnect_cb=channel._on_disconnect,
        )

    monkeypatch.setattr(channel, "_make_client", fake_make_client)
    try:
        assert channel.start(timeout=0.05) is True
        state_names = [s for s, _ in states]
        assert "disconnected" not in state_names
        assert state_names[0] == signaling.STATE_CONNECTING
        assert state_names[-1] == signaling.STATE_CONNECTED
        assert any("broker 1/2" in d for _, d in states)
        assert any("broker 2/2" in d for _, d in states)
    finally:
        channel.stop()


def test_all_brokers_fail_emits_disconnected_once(monkeypatch) -> None:
    states: list[tuple[str, str]] = []
    channel = signaling.SignalingChannel(
        state_cb=lambda state, detail: states.append((state, detail)),
        reconnect=False,
    )
    channel.broker_index = 0
    monkeypatch.setattr(
        signaling,
        "BROKERS",
        [
            ("first.invalid", 8883, False),
            ("second.invalid", 8883, False),
        ],
    )

    def fake_make_client():
        return _FakeMqttClient(
            should_connect=False,
            on_connect_cb=channel._on_connect,
            on_disconnect_cb=channel._on_disconnect,
        )

    monkeypatch.setattr(channel, "_make_client", fake_make_client)
    try:
        assert channel.start(timeout=0.05) is False
        disconnected = [s for s, _ in states if s == signaling.STATE_DISCONNECTED]
        assert disconnected == [signaling.STATE_DISCONNECTED]
        assert "tüm broker denemeleri başarısız" in states[-1][1]
    finally:
        channel.stop()


def test_status_bar_shows_single_line_on_disconnect() -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    win._on_connection_state_changed("disconnected", "bağlantı kesildi")
    msg = win.statusBar().currentMessage()
    assert "\n" not in msg
    assert msg == "Bağlantı kesildi"
    assert "bağlantı kesildi" in win.connection_detail.text()
    win._on_connection_state_changed("reconnecting", "yeniden denenecek (2 sn)")
    assert win.statusBar().currentMessage() == "Bağlantı yeniden kuruluyor…"
    assert "\n" not in win.statusBar().currentMessage()
    win.close()
    app.processEvents()
