"""Qt sinyalleri üzerinden mevcut Schat oda çekirdeğini sunar."""

from __future__ import annotations

import threading
from typing import Callable

from PySide6.QtCore import QObject, Signal

from secretchat.room import Client, Host


class SessionController(QObject):
    status_changed = Signal(str)
    session_started = Signal(str, bool)  # oda kodu, kurucu mu?
    session_stopped = Signal()
    sas_requested = Signal(str, str)  # rol, SAS bilgisi
    message_received = Signal(str, str, bool)
    message_sent = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._room: Host | Client | None = None
        self._lock = threading.RLock()

    @property
    def room(self) -> Host | Client | None:
        with self._lock:
            return self._room

    def create_room(self, nickname: str) -> None:
        with self._lock:
            if self._room is not None:
                self.status_changed.emit("Önce açık oturumdan ayrılın.")
                return
            room = Host(nickname.strip() or "Misafir")
            self._room = room
        self._wire_callbacks(room)
        self._run("schat-room-start", lambda: self._start_host(room))

    def join_room(self, room_code: str, nickname: str) -> None:
        with self._lock:
            if self._room is not None:
                self.status_changed.emit("Önce açık oturumdan ayrılın.")
                return
            try:
                room = Client(nickname.strip() or "Misafir", room_code.strip().upper())
            except ValueError as exc:
                self.status_changed.emit(str(exc))
                return
            self._room = room
        self._wire_callbacks(room)
        self._run("schat-room-join", lambda: self._start_client(room))

    def _wire_callbacks(self, room: Host | Client) -> None:
        room.status_cb = self.status_changed.emit
        room.on_message = lambda sender, text, system, _msg_id="": self.message_received.emit(
            sender, text, system
        )
        room.on_sas = lambda value: self.sas_requested.emit(
            "host" if isinstance(room, Host) else "client", value
        )
        if isinstance(room, Client):
            room.on_rejected = lambda reason: self._client_rejected(room, reason)

    def _client_rejected(self, room: Client, reason: str) -> None:
        self.status_changed.emit(f"Katılım reddedildi: {reason}")
        self._run("schat-client-rejected", lambda: self._clear(room))

    def _start_host(self, room: Host) -> None:
        if room.start():
            self.session_started.emit(room.room_code, True)
        else:
            self._clear(room)

    def _start_client(self, room: Client) -> None:
        if not room.start():
            self._clear(room)

    def approve_sas(self, value: str) -> None:
        room = self.room
        if isinstance(room, Host):
            nickname, separator, _code = value.partition(": ")
            transcript = room.pending_transcripts.get(nickname) if separator else None
            if transcript:
                self._run(
                    "schat-peer-approve",
                    lambda: self._approve_peer(room, nickname, transcript),
                )
            else:
                self.status_changed.emit("Katılımcı doğrulama isteği artık etkin değil.")
            return

        if isinstance(room, Client):
            self._run("schat-sas-approve", lambda: self._approve_client(room))

    def _approve_peer(self, room: Host, nickname: str, transcript: str) -> None:
        if room.approve_peer(nickname, transcript):
            self.status_changed.emit(f"{nickname} için SAS doğrulandı; katılım kabul edildi.")
        else:
            self.status_changed.emit(f"{nickname} için doğrulama onayı gönderilemedi.")

    def _approve_client(self, room: Client) -> None:
        if not room.approve_sas():
            self.status_changed.emit("SAS onayı gönderilemedi.")
            return
        if room.wait_joined():
            self.session_started.emit(room.room_code, False)
        else:
            reason = room.last_error or "Oda anahtarı zamanında alınamadı."
            self.status_changed.emit(reason)
            self._clear(room)

    def reject_sas(self, value: str) -> None:
        room = self.room
        if isinstance(room, Host):
            nickname, separator, _code = value.partition(": ")
            transcript = room.pending_transcripts.get(nickname) if separator else None
            if transcript:
                self._run("schat-peer-reject", lambda: room.reject_peer(nickname, transcript))
            return
        if isinstance(room, Client):
            room.last_error = "SAS doğrulanmadı; katılım iptal edildi."
            self._run("schat-sas-reject", lambda: self._stop_room(room))

    def send_message(self, text: str) -> None:
        room = self.room
        cleaned = text.strip()
        if room is None or not cleaned:
            return
        self._run("schat-send-message", lambda: self._send_message(room, cleaned))

    def _send_message(self, room: Host | Client, text: str) -> None:
        try:
            sent = room.send_chat(text)
        except Exception as exc:
            self.status_changed.emit(f"Mesaj gönderilemedi: {exc}")
            return
        if sent:
            self.message_sent.emit(text)

    def leave_room(self) -> None:
        room = self.room
        if room is not None:
            self._run("schat-room-leave", lambda: self._stop_room(room))

    def shutdown(self) -> None:
        """Kapatma sırasında geçici oda sırlarını ve bağlantıyı kapat."""
        with self._lock:
            room = self._room
            self._room = None
        if room is not None:
            try:
                room.leave()
            except Exception:
                room.stop()

    def _stop_room(self, room: Host | Client) -> None:
        try:
            room.leave()
        finally:
            self._clear(room)

    def _clear(self, room: Host | Client) -> None:
        with self._lock:
            if self._room is not room:
                return
            self._room = None
        try:
            room.stop()
        except Exception:
            pass
        self.session_stopped.emit()

    @staticmethod
    def _run(name: str, operation: Callable[[], None]) -> None:
        threading.Thread(target=operation, name=name, daemon=True).start()
