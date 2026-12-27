"""Qt sinyalleri üzerinden mevcut Schat oda çekirdeğini sunar."""

from __future__ import annotations

import threading
from datetime import datetime
from typing import Callable

from PySide6.QtCore import QObject, Signal

from secretchat import honeypot, media, nicknames
from secretchat.room import Client, Host


class SessionController(QObject):
    status_changed = Signal(str)
    connection_state_changed = Signal(str, str)  # durum, ayrıntı
    transport_changed = Signal(str)  # "relay" / "p2p" (çekirdekten)
    session_started = Signal(str, bool)  # oda kodu, kurucu mu?
    session_stopped = Signal()
    sas_requested = Signal(str, str)  # rol, SAS bilgisi
    members_changed = Signal(object)
    message_received = Signal(str, str, bool, str)
    image_received = Signal(str, str, str, str)
    message_edited = Signal(str, str, str)
    message_deleted = Signal(str, str)
    message_send_finished = Signal(str, bool, str, str)  # text, success, id, sender
    image_sent = Signal(str, str, str, str, str)  # id, sender, data, caption, format
    security_event = Signal(str, str, str)  # olay kodu, kısa açıklama, önem (info/warning/security)
    security_log_cleared = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._room: Host | Client | None = None
        self._lock = threading.RLock()
        self._last_connection_state: tuple[str, str] | None = None
        self._security_log: list[dict[str, str]] = []
        self._key_rotations = 0
        self._sas_verified_count = 0
        self._sas_status = "none"  # none / pending / verified / rejected
        self._pending_sas_nick = ""

    @property
    def room(self) -> Host | Client | None:
        with self._lock:
            return self._room

    def get_status(self) -> dict[str, str | bool | None]:
        """Durum bilgisi için dar okuma API'si (UI durum çekmek için kullanır)."""
        room = self.room
        channel = room.channel if room is not None else None
        return {
            "connection_state": channel.state if channel is not None else "disconnected",
            "transport": room.transport if room is not None else "relay",
            "room_code": getattr(room, "room_code", None),
            "is_host": isinstance(room, Host),
        }

    def get_security_summary(self) -> dict[str, str | int | bool]:
        """Canlı oturum güvenlik özeti (yalnızca RAM'deki gerçek durumdan)."""
        with self._lock:
            room = self._room
            return {
                "active": room is not None,
                "is_host": isinstance(room, Host),
                "transport": room.transport if room is not None else "relay",
                "sas_status": self._sas_status,
                "sas_verified_count": self._sas_verified_count,
                "pending_sas_nick": self._pending_sas_nick,
                "key_rotations": self._key_rotations,
            }

    @property
    def security_log(self) -> list[dict[str, str]]:
        with self._lock:
            return list(self._security_log)

    def log_security_event(self, code: str, text: str, level: str = "info") -> None:
        """RAM güvenlik günlüğüne tek satırlık içeriksiz/yolsuz olay ekler."""
        safe_level = level if level in {"info", "warning", "security"} else "info"
        entry = {
            "time": datetime.now().strftime("%H:%M:%S"),
            "code": str(code),
            "text": str(text),
            "level": safe_level,
        }
        with self._lock:
            self._security_log.append(entry)
        self.security_event.emit(entry["code"], entry["text"], entry["level"])

    def clear_security_log(self) -> None:
        """Yalnızca bellekteki günlük listesini temizler."""
        with self._lock:
            self._security_log.clear()
        self.security_log_cleared.emit()

    def record_chat_exported(self) -> None:
        """Dosya yolu veya içerik yazmadan dışa aktarma olayını kaydeder."""
        self.log_security_event("chat_exported", "Sohbet dışa aktarıldı", "info")

    def _reset_security_state(self) -> None:
        with self._lock:
            self._security_log.clear()
            self._key_rotations = 0
            self._sas_verified_count = 0
            self._sas_status = "none"
            self._pending_sas_nick = ""
        self.security_log_cleared.emit()

    def create_room(self, nickname: str) -> None:
        valid, resolved_nickname = nicknames.resolve_nickname(nickname)
        if not valid:
            self.status_changed.emit(resolved_nickname)
            return
        with self._lock:
            if self._room is not None:
                self.status_changed.emit("Önce açık oturumdan ayrılın.")
                return
            room = Host(resolved_nickname)
            self._room = room
        self._reset_security_state()
        self.log_security_event("room_created", "Oda oluşturuldu", "security")
        self._wire_callbacks(room)
        self._run("schat-room-start", lambda: self._start_host(room))

    def join_room(self, room_code: str, nickname: str) -> None:
        if honeypot.is_trap_room(room_code):
            honeypot.alert(
                "honeypot-join-input",
                "tuzak oda koduyla katılım denemesi",
            )
            self.status_changed.emit("Oda bulunamadı.")
            return
        valid, resolved_nickname = nicknames.resolve_nickname(nickname)
        if not valid:
            self.status_changed.emit(resolved_nickname)
            return
        with self._lock:
            if self._room is not None:
                self.status_changed.emit("Önce açık oturumdan ayrılın.")
                return
            try:
                room = Client(resolved_nickname, room_code.strip().upper())
            except ValueError as exc:
                self.status_changed.emit(str(exc))
                return
            self._room = room
        self._reset_security_state()
        self.log_security_event("join_requested", "Odaya katılma istendi", "info")
        self._wire_callbacks(room)
        self._run("schat-room-join", lambda: self._start_client(room))

    def _wire_callbacks(self, room: Host | Client) -> None:
        room.status_cb = self.status_changed.emit
        room.on_connection_state = lambda state, detail: self._on_connection_state(
            state, detail, room
        )
        room.on_message = lambda sender, text, system, msg_id="": self.message_received.emit(
            sender, text, system, msg_id
        )
        room.on_image = lambda sender, image, caption, msg_id="": self.image_received.emit(
            sender, image, caption, msg_id
        )
        room.on_edit = lambda sender, msg_id, text: self.message_edited.emit(
            sender, msg_id, text
        )
        room.on_delete = lambda sender, msg_id: self.message_deleted.emit(sender, msg_id)
        room.on_members = lambda names: self.members_changed.emit(list(names))
        room.on_sas = lambda value: self._on_sas_event(room, value)
        room.on_security_event = lambda code, text: self._on_room_security_event(code, text)
        if isinstance(room, Client):
            room.on_rejected = lambda reason: self._client_rejected(room, reason)

    def _on_room_security_event(self, code: str, text: str) -> None:
        if code == "key_rotated":
            with self._lock:
                self._key_rotations += 1
            self.log_security_event(code, text, "security")
        elif code in {"member_joined", "member_left"}:
            self.log_security_event(code, text, "info")
        else:
            self.log_security_event(code, text, "info")

    def _on_sas_event(self, room: Host | Client, value: str) -> None:
        role = "host" if isinstance(room, Host) else "client"
        nickname, sep, _code = value.partition(": ")
        with self._lock:
            self._sas_status = "pending"
            self._pending_sas_nick = nickname if (role == "host" and sep) else ("Oda kurucusu" if role == "client" else "")
        who = self._pending_sas_nick or ("Katılımcı" if role == "host" else "Oda kurucusu")
        self.log_security_event("sas_requested", f"SAS doğrulaması istendi ({who})", "security")
        self.sas_requested.emit(role, value)

    def _on_connection_state(self, state: str, detail: str, room: Host | Client) -> None:
        current = (state, detail)
        with self._lock:
            if self._last_connection_state == current:
                return
            self._last_connection_state = current
        if state == "connected":
            self.log_security_event("connected", "Bağlantı kuruldu", "info")
        elif state == "reconnecting":
            self.log_security_event("reconnecting", "Bağlantı yeniden kuruluyor", "warning")
        elif state == "disconnected":
            self.log_security_event("disconnected", "Bağlantı kesildi", "warning")
        self.connection_state_changed.emit(state, detail)
        self.transport_changed.emit(room.transport)

    def _client_rejected(self, room: Client, reason: str) -> None:
        self.status_changed.emit(f"Katılım reddedildi: {reason}")
        self._run("schat-client-rejected", lambda: self._clear(room))

    def _start_host(self, room: Host) -> None:
        if room.start():
            self.members_changed.emit([room.nickname])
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
            with self._lock:
                self._sas_status = "verified"
                self._sas_verified_count += 1
                if self._pending_sas_nick == nickname:
                    self._pending_sas_nick = ""
            self.log_security_event("sas_approved", f"SAS onaylandı ({nickname} · katılımcı)", "security")
            self.status_changed.emit(f"{nickname} için SAS doğrulandı; katılım kabul edildi.")
        else:
            self.status_changed.emit(f"{nickname} için doğrulama onayı gönderilemedi.")

    def _approve_client(self, room: Client) -> None:
        if not room.approve_sas():
            self.status_changed.emit("SAS onayı gönderilemedi.")
            return
        with self._lock:
            self._sas_status = "verified"
            self._sas_verified_count = 1
            self._pending_sas_nick = ""
        self.log_security_event("sas_approved", "SAS onaylandı (oda kurucusu)", "security")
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
                with self._lock:
                    self._sas_status = "rejected"
                    if self._pending_sas_nick == nickname:
                        self._pending_sas_nick = ""
                self.log_security_event("sas_rejected", f"SAS reddedildi ({nickname} · katılımcı)", "warning")
                self._run("schat-peer-reject", lambda: room.reject_peer(nickname, transcript))
            return
        if isinstance(room, Client):
            with self._lock:
                self._sas_status = "rejected"
                self._pending_sas_nick = ""
            self.log_security_event("sas_rejected", "SAS reddedildi (oda kurucusu)", "warning")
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
        except Exception:
            self.status_changed.emit("Mesaj gönderilemedi.")
            self.message_send_finished.emit(text, False, "", room.nickname)
            return
        if sent:
            self.message_send_finished.emit(text, True, str(sent), room.nickname)
        else:
            self.message_send_finished.emit(text, False, "", room.nickname)

    def send_image(self, path: str, caption: str) -> None:
        room = self.room
        if room is None:
            return
        self._run("schat-send-image", lambda: self._send_image(room, path, caption))

    def _send_image(self, room: Host | Client, path: str, caption: str) -> None:
        try:
            prepared = media.prepare_image(path, caption=caption)
            sent = room.send_image(
                prepared["b64"], prepared["caption"], prepared["w"], prepared["h"]
            )
        except ValueError as exc:
            self.status_changed.emit(f"Fotoğraf gönderilemedi: {exc}")
            return
        except Exception:
            self.status_changed.emit("Fotoğraf gönderilemedi.")
            return
        if sent:
            self.image_sent.emit(
                str(sent), room.nickname, prepared["b64"], prepared["caption"], prepared["fmt"]
            )

    def edit_message(self, msg_id: str, text: str) -> None:
        room = self.room
        if room is not None:
            self._run("schat-edit-message", lambda: self._edit_message(room, msg_id, text))

    def _edit_message(self, room: Host | Client, msg_id: str, text: str) -> None:
        try:
            if room.send_edit(msg_id, text):
                self.message_edited.emit(room.nickname, msg_id, text)
            else:
                self.status_changed.emit("Mesaj düzenlemesi gönderilemedi.")
        except Exception:
            self.status_changed.emit("Mesaj düzenlenemedi.")

    def delete_message(self, msg_id: str) -> None:
        room = self.room
        if room is not None:
            self._run("schat-delete-message", lambda: self._delete_message(room, msg_id))

    def _delete_message(self, room: Host | Client, msg_id: str) -> None:
        try:
            if room.send_delete(msg_id):
                self.message_deleted.emit(room.nickname, msg_id)
            else:
                self.status_changed.emit("Mesaj silme isteği gönderilemedi.")
        except Exception:
            self.status_changed.emit("Mesaj silinemedi.")

    def leave_room(self) -> None:
        room = self.room
        if room is not None:
            self._run("schat-room-leave", lambda: self._stop_room(room))

    def shutdown(self) -> None:
        """Kapatma sırasında geçici oda sırlarını ve bağlantıyı kapat."""
        with self._lock:
            room = self._room
            self._room = None
            self._last_connection_state = ("disconnected", "")
        if room is not None:
            try:
                room.leave()
            except Exception:
                room.stop()
        self._reset_security_state()
        self.session_stopped.emit()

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
            self._last_connection_state = ("disconnected", "")
        try:
            room.stop()
        except Exception:
            pass
        self._reset_security_state()
        self.connection_state_changed.emit("disconnected", "")
        self.session_stopped.emit()

    @staticmethod
    def _run(name: str, operation: Callable[[], None]) -> None:
        threading.Thread(target=operation, name=name, daemon=True).start()
