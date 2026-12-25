"""PySide6 uygulama servisinin çekirdekten bağımsız akış testleri."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from desktop.services import session_controller as service


class FakeHost:
    def __init__(self, nickname: str) -> None:
        self.nickname = nickname
        self.room_code = "ABCDE"
        self.status_cb = None
        self.on_message = None
        self.on_image = None
        self.on_edit = None
        self.on_delete = None
        self.on_members = None
        self.on_sas = None

    def start(self) -> bool:
        return True

    def send_chat(self, text: str) -> str:
        return "msg-1"

    def leave(self) -> None:
        pass

    def stop(self) -> None:
        pass


def _run_inline(monkeypatch) -> None:
    monkeypatch.setattr(service.SessionController, "_run", staticmethod(lambda _name, op: op()))


def test_create_room_and_send_message(monkeypatch) -> None:
    _run_inline(monkeypatch)
    monkeypatch.setattr(service, "Host", FakeHost)
    controller = service.SessionController()
    started = []
    sent = []
    controller.session_started.connect(lambda code, is_host: started.append((code, is_host)))
    controller.message_send_finished.connect(lambda *args: sent.append(args))

    controller.create_room("berke")
    controller.send_message("  merhaba  ")

    assert started == [("ABCDE", True)]
    assert sent == [("merhaba", True, "msg-1", "berke")]
    assert isinstance(controller.room, FakeHost)


def test_trap_room_is_rejected_before_client_creation(monkeypatch) -> None:
    _run_inline(monkeypatch)
    created = []

    def unexpected_client(*args):
        created.append(args)
        raise AssertionError("tuzak kodunda Client oluşturulmamalı")

    monkeypatch.setattr(service, "Client", unexpected_client)
    monkeypatch.setattr(service.honeypot, "alert", lambda *_args: None)
    controller = service.SessionController()
    statuses = []
    controller.status_changed.connect(statuses.append)

    controller.join_room(service.honeypot.trap_rooms()[0], "berke")

    assert created == []
    assert controller.room is None
    assert statuses == ["Oda bulunamadı."]


def test_shutdown_clears_active_room(monkeypatch) -> None:
    _run_inline(monkeypatch)
    monkeypatch.setattr(service, "Host", FakeHost)
    controller = service.SessionController()
    controller.create_room("berke")
    room = controller.room

    controller.shutdown()

    assert controller.room is None
    assert room is not None
