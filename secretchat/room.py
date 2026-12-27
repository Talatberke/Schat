"""Oturum katmanı: oda kurma, katılma, el sıkışma ve grup anahtarı dağıtımı.

Akış (relay modu — P2P aynı zarfları UDP üzerinden taşır):
  Kurucu : broker'a bağlanır, rastgele ODA KODU üretir, topic dinler.
  Katılan: kod + ECDH pub -> HELLO
  Kurucu : host pub + ECIES ile sarılı "host onayı" -> HELLO_BACK
           (böylece katılan, host'un gerçekten o pub'ın sahibi olduğunu
            ECDH üzerinden kanıtlar; MITM SAS ile kontrol edilir)
  Katılan: şifreli ACK -> HELLO_BACK_ACK
  Kurucu : grup anahtarını herkese ECIES ile sarar -> MEMBER_JOIN
  Herkes : DATA zarfları (grup anahtarıyla AES-256-GCM)
"""
from __future__ import annotations

import json
import logging
import os
import queue
import random
import secrets
import threading
import time
import math
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import config, crypto, honeypot, messages
from .security import KeyedRateLimiter, RateLimiter
from .signaling import SignalingChannel, topic_for

logger = logging.getLogger("secretchat.room")

StatusCb = Optional[Callable[[str], None]]
LogCb = Optional[Callable[[str], None]]

# ---------------------------------------------------------------- yardımcılar


def generate_room_code() -> str:
    """Kopyalanabilir kısa oda kodu üret (örn. 3K7QX)."""
    alphabet = config.ROOM_CODE_ALPHABET
    return "".join(secrets.choice(alphabet) for _ in range(config.ROOM_CODE_LENGTH))


def sas_of(pub_a: bytes, pub_b: bytes) -> str:
    """İki tarafın gördüğü ortak doğrulama kodu."""
    return crypto.compute_sas(pub_a, pub_b)


# ---------------------------------------------------------------- temel sınıf


class _Base:
    """Kurucu ve katılanın ortak davranışları."""

    def __init__(self, nickname: str, status_cb: StatusCb = None,
                 log_cb: LogCb = None):
        self.nickname = nickname
        self.status_cb = status_cb
        self.log_cb = log_cb
        self.id_priv, self.id_pub = crypto.generate_signing_keypair()
        self.channel: Optional[SignalingChannel] = None
        self.running = False
        self.lock = threading.RLock()
        self._key_lock = threading.RLock()
        self._rotating_key = False
        self.rate_limiter = RateLimiter()
        # -- gelen trafik denetimi (inbound flood / DoS koruması) --
        self._hello_limiter = RateLimiter(config.INBOUND_BURST, config.INBOUND_RATE)
        self._peer_limiter = KeyedRateLimiter(config.INBOUND_BURST, config.INBOUND_RATE,
                                              max_keys=200)
        # -- tekrar-savunması: mid/nonce -> zaman damgası (sınırlı önbellek) --
        self._seen_tokens: Dict[str, float] = {}
        self._tokens_lock = threading.Lock()
        self.is_honeypot = False  # tuzak (decoy) oda bayrağı
        self.on_message: Optional[Callable[[str, str, bool], None]] = None
        self.on_image: Optional[Callable[[str, str, str], None]] = None  # sender, b64, caption
        self.on_edit: Optional[Callable[[str, str, str], None]] = None  # sender, msg_id, new_text
        self.on_delete: Optional[Callable[[str, str], None]] = None  # sender, msg_id
        self.on_peer_left: Optional[Callable[[str], None]] = None
        self.on_members: Optional[Callable[[List[str]], None]] = None
        self.on_sas: Optional[Callable[[str], None]] = None
        self.on_connection_state: Optional[Callable[[str, str], None]] = None
        self.on_security_event: Optional[Callable[[str, str], None]] = None
        self.members: Dict[str, Dict[str, Any]] = {}
        self._generation = 0

    @property
    def transport(self) -> str:
        """Çekirdeğin gerçek taşıma yolu (UI buradan okur, sabit metin yazmaz)."""
        return "relay"

    def _connection_state(self, state: str, detail: str) -> None:
        labels = {
            "connecting": "Bağlanıyor…",
            "connected": "Bağlandı · MQTT/TLS relay",
            "reconnecting": "Yeniden bağlanıyor…",
            "disconnected": "Bağlantı kesildi",
        }
        self._status(labels.get(state, state))
        if self.on_connection_state:
            try:
                self.on_connection_state(state, detail)
            except Exception:
                logger.debug("on_connection_state callback hatası")

    # ----- durum bildirimi

    def _status(self, text: str) -> None:
        if self.status_cb:
            try:
                self.status_cb(text)
            except Exception:
                pass

    def _log(self, text: str) -> None:
        if self.log_cb:
            try:
                self.log_cb(text)
            except Exception:
                pass

    def _security_event(self, code: str, text: str) -> None:
        cb = self.on_security_event
        if cb:
            try:
                cb(code, text)
            except Exception:
                logger.debug("on_security_event callback hatası")

    def _notify_members(self, names: List[str]) -> None:
        if self.on_members:
            try:
                self.on_members(list(names))
            except Exception:
                logger.debug("on_members callback hatası")

    # ----- tekrar / tazelik savunması

    def _is_duplicate(self, prefix: str, token: Any) -> bool:
        """mid/nonce tekrar mı? (TTL penceresi + MAX_SEEN_TOKENS boyut tavanı)."""
        if token is None:
            return False
        key = prefix + str(token)
        now = time.time()
        with self._tokens_lock:
            if key in self._seen_tokens:
                return True
            self._seen_tokens[key] = now
            if len(self._seen_tokens) > config.MAX_SEEN_TOKENS:
                # en eski ~%25'ini ayıkla — bellek şişmesi (DoS) engeli
                oldest = sorted(self._seen_tokens.items(), key=lambda kv: kv[1])
                for k, _ in oldest[: max(1, len(oldest) // 4)]:
                    del self._seen_tokens[k]
            return False

    @staticmethod
    def _ts_fresh(ts: Any) -> bool:
        """Zaman damgası MAX_CLOCK_SKEW penceresinde mi? (replay koruması)"""
        try:
            return abs(time.time() - float(ts)) <= config.MAX_CLOCK_SKEW
        except (TypeError, ValueError):
            return False

    # ----- kanal

    def _open_channel(self, topics: Tuple[str, ...]) -> bool:
        self.channel = SignalingChannel(
            status_cb=self._status, topics=topics, state_cb=self._connection_state
        )
        # Eğer ön-bağlantı probe'u bir kazanan broker belirlemiştik, iletelim.
        # SignalingChannel.start() bunu rotasyonun başına alır → soğuk başlatma bypass.
        preferred = getattr(self, "_preferred_broker", None)
        if preferred is not None:
            self.channel._preferred_broker = preferred
        self.channel.on_message = self._on_wire
        return self.channel.start()

    def stop(self) -> None:
        """Oturumu ve kanalı kapat."""
        self.running = False
        if self.channel is not None:
            try:
                self.channel.stop()
            except Exception:
                pass
            self.channel = None
        self.id_priv = None
        self.id_pub = b""
        self.nickname = ""
        self.status_cb = None
        self.log_cb = None
        self.on_message = None
        self.on_image = None
        self.on_edit = None
        self.on_delete = None
        self.on_peer_left = None
        self.on_members = None
        self.on_sas = None
        self.on_connection_state = None
        self.on_security_event = None
        self._peer_limiter.clear()

    def _on_wire(self, topic: str, payload: bytes) -> None:
        """Broker'dan gelen ham zarfı ayrıştırıp işleyiciye devret."""
        try:
            env = messages.decode_envelope(payload)
        except ValueError:
            return
        try:
            self.handle_envelope(env, topic)
        except Exception as exc:  # bozuk paket oturumu düşürmesin
            self._log(f"[hata] zarf işlenemedi: {exc}")

    def handle_envelope(self, env: Dict[str, Any], topic: str) -> None:
        raise NotImplementedError

    # ----- grup trafiği

    def _send_data(self, payload_json: str, key: bytes) -> bool:
        """Grup anahtarıyla şifreleyip Ed25519 ile imzalayarak DATA yayınla.

        İmza (sid = id_pub): alıcılar gönderenin gerçekten o kimlik sahibi
        olduğunu kanıtlar — sahte "sistem" mesajı ve takma ad taklidi (nick
        spoofing) imzasız/kötü imzalı zarflar reddedilerek engellenir.
        """
        with self._key_lock:
            # Ignore a pre-lock snapshot; rotation may have completed while
            # this sender waited for the key lock.
            key = getattr(self, "room_key", None)
            if key is None or self._rotating_key:
                return False
            raw = payload_json.encode("utf-8")
            blob = crypto.aesgcm_encrypt(key, raw)
            env = messages.new_envelope(
                messages.DATA, blob=crypto.b64e(blob),
                sid=crypto.b64e(self.id_pub),
                sig=crypto.b64e(crypto.sign(self.id_priv, raw)))
            return self._publish(env)

    def _publish(self, env: Dict[str, Any]) -> bool:
        if self.channel is None or not getattr(self.channel, "connected", False):
            return False
        return bool(self.channel.publish(self.data_topic, env))

    def _send_unavailable(self) -> bool:
        if self.channel is None or not getattr(self.channel, "connected", False):
            self._status("Broker bağlantısı yok; mesaj gönderilmedi.")
            return True
        if self._rotating_key:
            self._status("Oda anahtarı yenileniyor; biraz sonra tekrar deneyin.")
            return True
        return False

    def _rate_limited(self) -> None:
        delay = self.rate_limiter.time_until_available()
        self._status(f"Çok hızlı gönderim. Yaklaşık {delay:.1f} sn bekleyip tekrar deneyin.")

    def send_image(self, image_b64: str, caption: str = "",
                   w: int = 0, h: int = 0):
        """Fotoğrafı grup anahtarıyla yayınla (Host ve Client ortak).

        ``image_b64``: ``media.prepare_image`` çıktısı olmalıdır.
        Başarıda mesaj kimliği (``msg_id``) döner, başarısızlıkta ``False``.
        Dönüşün truthy olması eski ``if sent:`` kontrolleriyle uyumludur.
        """
        room_key = getattr(self, "room_key", None)
        if room_key is None:
            self._status("Henüz bağlı değilsin")
            return False
        if self._send_unavailable():
            return False
        try:
            payload = messages.make_image_payload(
                self.nickname, image_b64, caption, w, h)
        except ValueError as exc:
            self._status(str(exc))
            return False
        if not self.rate_limiter.allow():
            self._rate_limited()
            return False
        if not self._send_data(payload, room_key):
            self._status("Broker yayını kabul etmedi; mesaj gönderilmedi.")
            return False
        try:
            return json.loads(payload).get("msg_id") or True
        except Exception:
            return True

    def send_edit(self, msg_id: str, new_text: str) -> bool:
        """Kendi mesajında düzenleme yayınla (yalnızca sahibi çağırmalı)."""
        room_key = getattr(self, "room_key", None)
        if room_key is None:
            self._status("Henüz bağlı değilsin")
            return False
        if self._send_unavailable():
            return False
        try:
            payload = messages.make_edit_payload(self.nickname, msg_id, new_text)
        except ValueError as exc:
            self._status(str(exc))
            return False
        if not self.rate_limiter.allow():
            self._rate_limited()
            return False
        if not self._send_data(payload, room_key):
            self._status("Broker yayını kabul etmedi; değişiklik gönderilmedi.")
            return False
        return True

    def send_delete(self, msg_id: str) -> bool:
        """Kendi mesajında silme yayınla (yalnızca sahibi çağırmalı)."""
        room_key = getattr(self, "room_key", None)
        if room_key is None:
            self._status("Henüz bağlı değilsin")
            return False
        if self._send_unavailable():
            return False
        if not msg_id:
            return False
        if not self.rate_limiter.allow():
            self._rate_limited()
            return False
        try:
            payload = messages.make_delete_payload(self.nickname, msg_id)
        except ValueError as exc:
            self._status(str(exc))
            return False
        if not self._send_data(payload, room_key):
            self._status("Broker yayını kabul etmedi; silme gönderilmedi.")
            return False
        return True

    def _emit_group_payload(self, payload: messages.ChatPayload) -> None:
        """Çözülmüş grup yükünü doğru callback'e yönlendir.

        Metin → ``on_message``, fotoğraf → ``on_image`` (yoksa metin
        yedeği ``"[fotoğraf] <açıklama>"`` olarak ``on_message``'e düşer),
        düzenleme → ``on_edit``, silme → ``on_delete``.

        ``on_message``/``on_image`` eski 3-arg imzayla da çağrılabilir:
        önce ``msg_id``'li 4-arg denenir, ``TypeError``'da 3-arg'a düşülür.
        Böylece eski testler ve harici dinleyiciler kırılmaz.
        """
        try:
            kind = payload.kind
            if kind == messages.INNER_IMAGE:
                mid = payload.msg_id or ""
                if self.on_image is not None:
                    try:
                        self.on_image(payload.sender, payload.image,
                                      payload.caption or "", mid)
                    except TypeError:
                        self.on_image(payload.sender, payload.image,
                                      payload.caption or "")
                elif self.on_message is not None:
                    fallback = ("[fotoğraf]" +
                                (f" {payload.caption}" if payload.caption else ""))
                    self._call_message(payload.sender, fallback, False, mid)
            elif kind == messages.INNER_EDIT:
                if self.on_edit is not None:
                    self.on_edit(payload.sender, payload.msg_id or "",
                                 payload.text or "")
                elif self.on_message is not None:
                    self._call_message(payload.sender, payload.text or "",
                                       False, payload.msg_id or "")
            elif kind == messages.INNER_DELETE:
                if self.on_delete is not None:
                    self.on_delete(payload.sender, payload.msg_id or "")
            elif self.on_message is not None:
                is_system = payload.sender == "sistem"
                text = payload.text
                self._call_message(payload.sender, text, is_system,
                                   payload.msg_id or "")
        except Exception:
            logger.debug("grup yükü callback hatası")

    def _call_message(self, sender: str, text: str, system: bool,
                      msg_id: str = "") -> None:
        """``on_message``'i msg_id uyumlu çağır (eski 3-arg'e geri düşer)."""
        cb = self.on_message
        if cb is None:
            return
        try:
            cb(sender, text, system, msg_id)
        except TypeError:
            cb(sender, text, system)

    def _decrypt_data(self, env: Dict[str, Any], key: bytes
                      ) -> Optional[Tuple[messages.ChatPayload, bytes]]:
        """DATA zarfını çöz + Ed25519 imzasını doğrula.

        Dönüş: (payload, sid) — sid, imzalayanın id_pub'ıdır; çağıran taraf
        göndereni üye listesi / host_pub ile karşılaştırır (kimlik bağlama).
        Anahtarı olmayan, imzasız veya yanlış imzalı zarflar kesin reddedilir.
        """
        if key is None:
            return None
        try:
            blob = crypto.b64d(env["blob"])
            plain = crypto.aesgcm_decrypt(key, blob)
            sid = crypto.b64d(env["sid"])
            sig = crypto.b64d(env["sig"])
        except Exception:
            return None
        if not crypto.verify(sid, plain, sig):
            logger.warning("DATA imzası doğrulanamadı — zarf düşürüldü")
            return None
        try:
            data = json.loads(plain.decode("utf-8"))
            payload = messages.parse_chat_payload(data)
        except Exception:
            return None
        # gelen metni de temizle (uzunluk / kontrol karakteri savunması)
        if payload.kind == messages.INNER_CHAT:
            payload.text = messages.sanitize_text(payload.text)
        elif payload.kind == messages.INNER_EDIT:
            if not payload.msg_id:
                return None
            payload.text = messages.sanitize_text(payload.text)
            if not payload.text:
                return None
        elif payload.kind == messages.INNER_DELETE:
            if not payload.msg_id:
                return None
        elif payload.kind == messages.INNER_IMAGE:
            ok, _ = messages.validate_image_b64(payload.image)
            if not ok:
                return None
            payload.caption = messages.sanitize_text(
                payload.caption or "")[:config.IMAGE_CAPTION_MAX]
        return payload, sid


# ---------------------------------------------------------------- KURUCU (host)


class Host(_Base):
    """Oda kurucusu: kod üretir, el sıkışır, grup anahtarını dağıtır."""

    def __init__(self, nickname: str, status_cb: StatusCb = None,
                 log_cb: LogCb = None, room_code: Optional[str] = None):
        super().__init__(nickname, status_cb, log_cb)
        if room_code is not None:
            ok, code_or_reason = messages.validate_room_code(room_code)
            if not ok:
                raise ValueError(code_or_reason)
            self.room_code = code_or_reason
        else:
            self.room_code = generate_room_code()
        self.data_topic = topic_for(self.room_code, "data")
        self.ctrl_topic = topic_for(self.room_code, "ctrl")
        self.eph_priv, self.eph_pub = crypto.generate_ecdh_keypair()
        # KRITİK DÜZELTME: oda anahtarı oda kodundan TÜRETİLMEZ.
        # Kod, topic adında broker'a açık olduğu için (sc/v4/CODE/...) koddan
        # türetilen herhangi bir anahtar broker'ın tüm grup trafiğini
        # çözebilmesi anlamına gelirdi (E2EE bypass). Anahtar artık rastgele
        # üretilir ve yalnızca ECIES ile üyelere dağıtılır.
        self.room_key = secrets.token_bytes(32)
        self.session_keys: Dict[str, bytes] = {}       # nickname -> AES anahtarı
        self.member_pubs: Dict[str, bytes] = {}        # nickname -> id_pub
        self.member_wraps: Dict[str, bytes] = {}       # nickname -> grup anahtarı sarmalı
        self.pending_sas: Dict[str, str] = {}
        self.pending_transcripts: Dict[str, str] = {}
        self.approved_peers: set[str] = set()
        self._peer_nonces: Dict[str, str] = {}
        self._pending_acks: Dict[str, Dict[str, Any]] = {}
        self._reject_count = 0

    # ----- başlatma

    def start(self) -> bool:
        """Broker'a bağlan ve odayı duyur."""
        if not self._open_channel((self.data_topic, self.ctrl_topic)):
            self._status("Broker'a ulaşılamadı (internet yok?)")
            return False
        self.running = True
        self._status("Oda hazır")
        threading.Thread(target=self._announce_loop, daemon=True).start()
        return True

    def _announce_loop(self) -> None:
        """Katılanlar için topic dinleme yapılır; duyuru zarfları yayımlanır."""
        logger.debug("announce_loop başladı")
        try:
            while self.running:
                try:
                    env = messages.new_envelope(
                        messages.HELLO_BACK,  # duyuru tipi: "oda açık"
                        room=self.room_code,
                        host=self.nickname,
                        eph_pub=crypto.b64e(self.eph_pub),
                        id_pub=crypto.b64e(self.id_pub),
                        announce=True,
                    )
                    self._publish(env)
                except Exception:
                    logger.error("announce_loop iterasyon hatası")
                time.sleep(config.ANNOUNCE_POLL)
        except Exception:
            logger.critical("announce_loop beklenmedik hata — thread sonlandı")
        finally:
            logger.debug("announce_loop bitti (running=%s)", self.running)

    # ----- el sıkışma

    def handle_envelope(self, env: Dict[str, Any], topic: str) -> None:
        kind = env.get("t")

        # Kendi duyurularını yut (mid tekrar savunması — sınırlı önbellek).
        if self._is_duplicate("m:", env.get("mid")):
            return

        if kind == messages.HELLO and env.get("announce") is None:
            self._on_hello(env)
        elif kind == messages.HELLO_BACK_ACK:
            self._on_hb_ack(env)
        elif kind == messages.DATA:
            self._on_data(env)
        elif kind == messages.BYE:
            self._on_bye(env)

    def _reject_hello(self, env: Dict[str, Any], reason: str, code: str) -> None:
        """Katılımı reddet (kanal yoksa sessizce geç)."""
        self._reject_count += 1
        reject = messages.new_envelope(
            messages.REJECT,
            to=env.get("mid"),
            reason=reason,
            code=code,
            reply_to=env.get("mid"),
            host=self.nickname,
            host_pub=crypto.b64e(self.id_pub),
        )
        reject["sig"] = crypto.b64e(crypto.sign(self.id_priv, self._reject_bytes(reject)))
        if self.channel is not None:
            self.channel.publish(self.ctrl_topic, reject)

    @staticmethod
    def _reject_bytes(env: Dict[str, Any]) -> bytes:
        fields = ("t", "to", "reply_to", "reason", "code", "host", "host_pub")
        return json.dumps({k: env[k] for k in fields}, sort_keys=True,
                          separators=(",", ":")).encode()

    def _on_hello(self, env: Dict[str, Any]) -> None:
        """Katılanın HELLO zarfı: Validasyon, tekil kullanıcı adı ve çoklu katılım denetimi."""
        # 0) Gelen sel kontrolü (inbound flood / DoS): ağır iş öncesi kota
        if not self._hello_limiter.allow():
            logger.warning("HELLO sel baskısı — zarf düşürüldü")
            return

        raw_nick = str(env.get("nick", ""))
        valid, nick_or_reason = messages.validate_nickname(raw_nick)
        if not valid:
            logger.warning("Geçersiz takma ad — HELLO reddedildi")
            self._reject_hello(env, nick_or_reason, messages.REASON_INVALID_NICK)
            return

        nick = nick_or_reason

        # ham kimlik anahtarlarını ERKEN ayrıştır (tuzak/kara liste denetimi)
        try:
            client_eph_pub = crypto.b64d(env["eph_pub"])
            client_id_pub = crypto.b64d(env["id_pub"])
            client_nonce = crypto.b64d(env["nonce"])
        except Exception:
            logger.warning("Bozuk HELLO verisi — zarf reddedildi")
            return
        sid = crypto.b64e(client_id_pub)
        try:
            signed_hello = json.dumps({k: env[k] for k in ("t", "nick", "eph_pub", "id_pub", "nonce", "mid")},
                                      sort_keys=True, separators=(",", ":")).encode()
            if not crypto.verify(client_id_pub, signed_hello, crypto.b64d(env["sig"])):
                return
        except Exception:
            return

        # 1) HONEYPOT: tuzak takma ad veya kara listedeki oturum →
        #    anında ret + yönetici alarmı + IP/oturum kara listesi.
        #    Red mesajı STEALTH: normal bir "nick çakışması" gibi görünür.
        if honeypot.is_trap_nick(nick) or honeypot.is_banned(sid):
            honeypot.alert(
                "honeypot-hello",
                "tuzak veya kara listedeki oturumdan katılım denemesi")
            self._reject_hello(
                env,
                "Bu takma ad odadaki başka bir katılımcı tarafından kullanılıyor.",
                messages.REASON_NICKNAME_TAKEN)
            return

        # 1b) Tuzak (decoy) odaya HER katılım denemesi yetkisiz girişdir:
        #     sahte oda "cazip" davranır, katılımcıyı hemen kara listeler.
        if self.is_honeypot:
            honeypot.alert(
                "decoy-join-attempt",
                "tuzak odaya katılım denemesi")
            self._reject_hello(
                env, "Bu odaya şu anda katılınamıyor.",
                messages.REASON_NICKNAME_TAKEN)
            return

        # 1. Tekil Kullanıcı Adı Denetimi (Kurucu ve diğer üyelerle çakışma)
        with self.lock:
            if nick.lower() == self.nickname.lower():
                logger.warning("Kurucu takma adıyla katılım reddedildi")
                self._reject_hello(env, "Bu takma ad oda kurucusuna aittir. Lütfen farklı bir takma ad seçin.",
                                   messages.REASON_NICKNAME_TAKEN)
                return

            if any(m.lower() == nick.lower() for m in self.members):
                logger.warning("Kullanımdaki takma adla katılım reddedildi")
                self._reject_hello(env, "Bu takma ad odadaki başka bir katılımcı tarafından kullanılıyor.",
                                   messages.REASON_NICKNAME_TAKEN)
                return

        # 2. Çoklu Katılım (Duplicate Participation) Denetimi: Aynı istemci anahtarı zaten bağlı mı?
        with self.lock:
            if any(crypto.constant_time_eq(client_id_pub, existing_pub) for existing_pub in self.member_pubs.values()):
                logger.warning("Mükerrer istemci katılımı engellendi")
                self._reject_hello(env, "Bu cihaz/oturum zaten odaya bağlıdır (Çoklu katılım engellendi).",
                                   messages.REASON_DUPLICATE_CLIENT)
                return

        # 1-1 oturum anahtarı: kurucunun geçici ECDH anahtarı x katılanın pub'ı
        shared = crypto.derive_shared_secret(self.eph_priv, client_eph_pub)
        session_key = crypto.derive_session_key(shared)

        # Host onayı: katılanın nonce'unu oturum anahtarıyla şifrele -> katılan
        # bu nonce'u çözebiliyorsa host'un priv anahtarı gerçek (ECDH kanıtı).
        proof = crypto.aesgcm_encrypt(session_key, client_nonce)

        transcript = crypto.b64e(__import__("hashlib").sha256(json.dumps({
            "room": self.room_code, "nick": nick, "host": self.nickname,
            "client_eph": crypto.b64e(client_eph_pub),
            "client_id": crypto.b64e(client_id_pub),
            "client_nonce": crypto.b64e(client_nonce),
            "host_eph": crypto.b64e(self.eph_pub),
            "host_id": crypto.b64e(self.id_pub),
            "proof": crypto.b64e(proof),
        }, sort_keys=True, separators=(",", ":")).encode()).digest())

        back = messages.new_envelope(
            messages.HELLO_BACK,
            to=env.get("mid"),
            room=self.room_code,
            host=self.nickname,
            eph_pub=crypto.b64e(self.eph_pub),
            id_pub=crypto.b64e(self.id_pub),
            proof=crypto.b64e(proof),
            transcript=transcript,
            sig=crypto.b64e(crypto.sign(self.id_priv, transcript.encode())),
            reply_to=env.get("mid"),
        )
        self.channel.publish(self.ctrl_topic, back)

        # SAS kodunu hesapla ve UI'a bildir.
        sas = sas_of(self.id_pub, client_id_pub)
        with self.lock:
            self.pending_sas[nick] = sas
            self.member_pubs[nick] = client_id_pub
            self.session_keys[nick] = session_key
            self.pending_transcripts[nick] = transcript
            self._peer_nonces[nick] = crypto.b64e(client_nonce)
        if self.on_sas:
            try:
                self.on_sas(f"{nick}: {sas}")
            except Exception:
                logger.debug("on_sas callback hatası")
        self._status(f"{nick} el sıkışıyor...")

    def _on_hb_ack(self, env: Dict[str, Any]) -> None:
        """Katılan 1-1 anahtarı onayladı: grup anahtarını kendine sar."""
        nick = str(env.get("nick", ""))[:24]
        with self.lock:
            session_key = self.session_keys.get(nick)
            transcript = self.pending_transcripts.get(nick)
            pub = self.member_pubs.get(nick)
            if session_key is None or transcript is None or pub is None:
                return  # el sıkışma yok
            try:
                ack_sig = crypto.b64d(env["sig"])
                if env.get("transcript") != transcript or not crypto.verify(pub, transcript.encode(), ack_sig):
                    return
            except Exception:
                return
            if nick not in self.approved_peers:
                self._pending_acks[nick] = dict(env)
                return
            if nick in self.members:
                return  # zaten üye
            # Grup anahtarını katılanın kimlik pub'ı ile ECIES sar.
            id_pub = self.member_pubs.get(nick)
            if id_pub is None:
                return
            self.members[nick] = {"key": session_key, "joined": time.time()}
            self.pending_transcripts.pop(nick, None)
            self.approved_peers.discard(nick)
        self._rotate_room_key()
        self._security_event("member_joined", f"{nick} odaya katıldı")
        self._status(f"{nick} odaya katıldı")
        self._system(f"{nick} odaya katıldı")

    def _on_bye(self, env: Dict[str, Any]) -> None:
        nick = str(env.get("nick", ""))
        try:
            pub = self.member_pubs.get(nick)
            if pub is None or not self._ts_fresh(env.get("ts")) or self._is_duplicate("bye:", env.get("mid")):
                return
            signature = crypto.b64d(env["sig"])
            signed = json.dumps({"t": messages.BYE, "nick": nick, "mid": env["mid"], "ts": env["ts"]}, sort_keys=True, separators=(",", ":")).encode()
            if not crypto.verify(pub, signed, signature):
                return
        except Exception:
            return
        with self.lock:
            left = self.members.pop(nick, None)
            self.member_pubs.pop(nick, None)
            self.member_wraps.pop(nick, None)
            self.session_keys.pop(nick, None)
            self.pending_sas.pop(nick, None)
        if left:
            self._rotate_room_key()
            self._broadcast_members()
            self._security_event("member_left", f"{nick} odadan ayrıldı")
            self._system(f"{nick} odadan ayrıldı")
            if self.on_peer_left:
                try:
                    self.on_peer_left(nick)
                except Exception:
                    logger.debug("on_peer_left callback hatası")

    def approve_peer(self, nick: str, transcript: str) -> bool:
        """UI SAS doğrulamasından sonra aynı bekleyen transkripti onayla."""
        with self.lock:
            if self.pending_transcripts.get(nick) != transcript:
                return False
            self.approved_peers.add(nick)
            ack = self._pending_acks.pop(nick, None)
        if ack is not None:
            self._on_hb_ack(ack)
        return True

    def reject_peer(self, nick: str, transcript: str) -> bool:
        """Kullanıcı SAS'i reddettiğinde bekleyen geçici oturum verisini at."""
        with self.lock:
            if self.pending_transcripts.get(nick) != transcript:
                return False
            self.pending_transcripts.pop(nick, None)
            self.pending_sas.pop(nick, None)
            self.session_keys.pop(nick, None)
            self.member_pubs.pop(nick, None)
            self.approved_peers.discard(nick)
            self._pending_acks.pop(nick, None)
        reject = messages.new_envelope(messages.REJECT,
            reason="SAS doğrulaması host tarafından reddedildi.",
            code="sas_rejected", host=self.nickname, host_pub=crypto.b64e(self.id_pub))
        reject["sig"] = crypto.b64e(crypto.sign(self.id_priv, self._reject_bytes(reject)))
        self._publish(reject)
        return True

    def _rotate_room_key(self) -> None:
        """Üyelik değişiminde eski anahtarı iptal edip kalanlara yeni epoch dağıt."""
        with self._key_lock:
            self._rotating_key = True
            try:
                with self.lock:
                    self.room_key = secrets.token_bytes(32)
                    self._generation += 1
                    epoch = self._generation
                    wraps = [(n, crypto.ecies_encrypt(crypto.ed25519_pub_to_x25519(p), self.room_key))
                             for n, p in self.member_pubs.items() if n in self.members]
                self._security_event("key_rotated", f"Grup anahtarı döndürüldü (dönem {epoch})")
                for nick, wrap in wraps:
                    join = messages.new_envelope(messages.MEMBER_JOIN, nick=nick,
                                                 wrap=crypto.b64e(wrap), host=self.nickname,
                                                 epoch=self._generation, host_pub=crypto.b64e(self.id_pub))
                    join["sig"] = crypto.b64e(crypto.sign(self.id_priv, self._join_bytes(join)))
                    self._publish(join)
                self._broadcast_members()
            finally:
                self._rotating_key = False

    @staticmethod
    def _join_bytes(env: Dict[str, Any]) -> bytes:
        return json.dumps({k: env[k] for k in ("t", "nick", "wrap", "host", "epoch", "host_pub")},
                          sort_keys=True, separators=(",", ":")).encode()

    # ----- grup yönetimi

    def _broadcast_members(self) -> None:
        """Üye listesini oda anahtarıyla şifreli + host imzasıla yayınla.

        İçerik: nick -> id_pub haritası (alıcıların kimlik bağlama yapabilmesi
        için) ve host_pub. Yalnızca host'un Ed25519 imzasıyla kabul edilir.
        """
        if self.room_key is None:
            return  # oda kapandı
        with self.lock:
            names = sorted(self.members.keys()) + [self.nickname]
            pubs = {n: crypto.b64e(p) for n, p in self.member_pubs.items()}
            pubs[self.nickname] = crypto.b64e(self.id_pub)
        inner = {"names": names, "host": self.nickname,
                 "host_pub": crypto.b64e(self.id_pub), "pubs": pubs,
                 "ts": time.time()}
        raw = json.dumps(inner, separators=(",", ":")).encode("utf-8")
        blob = crypto.aesgcm_encrypt(self.room_key, raw)
        sig = crypto.sign(self.id_priv, raw)
        self._publish(messages.new_envelope(
            messages.MEMBERS, blob=crypto.b64e(blob),
            sid=crypto.b64e(self.id_pub), sig=crypto.b64e(sig)))
        self._notify_members(names)

    def send_chat(self, text: str):
        """Kurucunun sohbet mesajını grup anahtarıyla yayınla.

        Başarıda ``msg_id`` (düzenleme/silme için kimlik) döner,
        başarısızlıkta ``False``. Truthy kontrolü eski kodla uyumludur.
        """
        if self.room_key is None:
            self._status("Oda anahtarı hazır değil; mesaj gönderilmedi.")
            return False
        if self._send_unavailable():
            return False
        clean_text = messages.sanitize_text(text)
        if not clean_text:
            return False
        if not self.rate_limiter.allow():
            self._rate_limited()
            return False
        payload = messages.make_chat_payload(self.nickname, clean_text)
        if not self._send_data(payload, self.room_key):
            self._status("Broker yayını kabul etmedi; mesaj gönderilmedi.")
            return False
        try:
            return json.loads(payload).get("msg_id") or True
        except Exception:
            return True

    def send_typing(self) -> None:
        """Yazıyor bildirimi."""
        payload = messages.make_chat_payload(self.nickname, "", messages.INNER_TYPING)
        self._send_data(payload, self.room_key)

    def leave(self) -> None:
        """Odadan ayrıl (kurucu için = kapat)."""
        self.stop()

    def stop(self) -> None:
        """Oturumu ve kanalı kapat, durum değişkenlerini ve sırları sıfırla."""
        super().stop()
        with self.lock:
            self.members.clear()
            self.session_keys.clear()
            self.member_pubs.clear()
            self.member_wraps.clear()
            self.pending_sas.clear()
            self.pending_transcripts.clear()
            self.approved_peers.clear()
            self._pending_acks.clear()
        # oturum sırlarını bellekten düşür (Python bayt silinemez; referans
        # bırakmamak GC'ye temizletir) + tekrar önbelleğini boşalt
        self.room_key = None
        self.eph_priv = None
        self.room_code = ""
        with self._tokens_lock:
            self._seen_tokens.clear()

    # ----- gelen veri

    def _on_data(self, env: Dict[str, Any]) -> None:
        result = self._decrypt_data(env, self.room_key)
        if result is None:
            return
        payload, sid = result

        # kişi başı gelen kotası (flood/DoS)
        if not self._peer_limiter.allow("d:" + crypto.b64e(sid)):
            logger.warning("DATA rate limit aşıldı — zarf düşürüldü")
            return
        # replay penceresi + payload nonce tekilleştirme
        if not self._ts_fresh(payload.ts) or self._is_duplicate(
                "n:", f"{payload.sender}:{payload.nonce}"):
            logger.warning("Tekrarlanan/eski DATA — zarf düşürüldü")
            return
        if payload.kind == messages.INNER_TYPING:
            return
        # Broker kendi mesajımızı geri yansıtır; yut.
        if payload.sender == self.nickname:
            return
        if payload.sender == "sistem":
            # Host's own relay echo was already emitted locally by _system().
            # Any other signer claiming the reserved system nickname is spoofed.
            if not crypto.constant_time_eq(sid, self.id_pub):
                logger.warning("Sahte sistem mesajı — düşürüldü")
            return
        # kimlik bağlama: gönderen kayıtlı bir üye olmalı
        # (üye olmayan sid / sahte zarf burada düşer)
        expected_nick = next((n for n, pub in self.member_pubs.items()
                              if crypto.constant_time_eq(sid, pub)), None)
        if expected_nick != payload.sender:
            logger.warning("Üye olmayan gönderenden DATA — düşürüldü")
            return
        self._emit_group_payload(payload)

    def _system(self, text: str) -> None:
        """Sistem mesajını da şifreli yayınla (herkes görsün)."""
        payload = messages.make_chat_payload("sistem", text)
        self._send_data(payload, self.room_key)
        if self.on_message:
            try:
                self.on_message("sistem", text, True)
            except Exception:
                pass


# ---------------------------------------------------------------- KATILAN (client)


class Client(_Base):
    """Odaya katılan taraf: kod + nickname ile bağlanır."""

    def __init__(self, nickname: str, room_code: str, status_cb: StatusCb = None,
                 log_cb: LogCb = None):
        super().__init__(nickname, status_cb, log_cb)
        # MQTT topic joker enjeksiyonuna (`+` / `#`) karşı sıkı kod doğrulama
        ok, code_or_reason = messages.validate_room_code(room_code)
        if not ok:
            raise ValueError(code_or_reason)
        self.room_code = code_or_reason
        self.data_topic = topic_for(self.room_code, "data")
        self.ctrl_topic = topic_for(self.room_code, "ctrl")
        self.eph_priv, self.eph_pub = crypto.generate_ecdh_keypair()
        self.nonce = os.urandom(16)
        self.session_key: Optional[bytes] = None
        self.room_key: Optional[bytes] = None
        self.host_pub: Optional[bytes] = None
        self.sas: Optional[str] = None
        self.transcript: Optional[str] = None
        self.last_error: str = ""
        self.on_rejected: Optional[Callable[[str], None]] = None
        self._member_pubs: Dict[str, bytes] = {}  # nick -> id_pub (kimlik bağlama)
        self._handshake_done = threading.Event()
        self._joined = threading.Event()

    # ----- başlatma

    def start(self) -> bool:
        """Broker'a bağlan ve el sıkışmayı başlat."""
        if not self._open_channel((self.data_topic, self.ctrl_topic)):
            self._status("Broker'a ulaşılamadı (internet yok?)")
            return False
        self.running = True
        self._status("Odaya bağlanılıyor...")
        threading.Thread(target=self._handshake_loop, daemon=True).start()
        threading.Thread(target=self._keepalive_loop, daemon=True).start()
        return True

    def wait_joined(self, timeout: float = config.CONNECT_TIMEOUT) -> bool:
        """El sıkışma + grup anahtarı tamamlanana kadar bekler."""
        return self._joined.wait(timeout)

    # ----- el sıkışma

    def _handshake_loop(self) -> None:
        logger.debug("handshake_loop başladı")
        try:
            deadline = time.time() + config.CONNECT_TIMEOUT
            sent = 0
            while self.running and time.time() < deadline and not self._handshake_done.is_set():
                try:
                    hello = messages.new_envelope(
                        messages.HELLO,
                        nick=self.nickname,
                        eph_pub=crypto.b64e(self.eph_pub),
                        id_pub=crypto.b64e(self.id_pub),
                        nonce=crypto.b64e(self.nonce),
                    )
                    signed = json.dumps({k: hello[k] for k in ("t", "nick", "eph_pub", "id_pub", "nonce", "mid")},
                                        sort_keys=True, separators=(",", ":")).encode()
                    hello["sig"] = crypto.b64e(crypto.sign(self.id_priv, signed))
                    signed = json.dumps({k: hello[k] for k in ("t", "nick", "eph_pub", "id_pub", "nonce", "mid")},
                                        sort_keys=True, separators=(",", ":")).encode()
                    hello["sig"] = crypto.b64e(crypto.sign(self.id_priv, signed))
                    self.channel.publish(self.ctrl_topic, hello)
                    sent += 1
                except Exception as exc:
                    logger.error("handshake_loop HELLO gönderme hatası")
                self._handshake_done.wait(1.0)
            if not self._handshake_done.is_set():
                if not self.last_error:
                    self.last_error = "Oda bulunamadı veya el sıkışma zaman aşımı"
                self._status(self.last_error)
        except Exception:
            logger.critical("handshake_loop beklenmedik hata — thread sonlandı")
            if not self.last_error:
                self.last_error = "El sıkışma sırasında beklenmeyen hata."
            self._status(self.last_error)
        finally:
            logger.debug("handshake_loop bitti (running=%s)", self.running)

    def _keepalive_loop(self) -> None:
        logger.debug("keepalive_loop başladı")
        try:
            while self.running:
                time.sleep(10)
                if self.running and self._joined.is_set():
                    try:
                        env = messages.new_envelope(messages.KEEPALIVE, nick=self.nickname)
                        self._publish(env)
                    except Exception:
                        logger.warning("keepalive_loop gönderme hatası")
        except Exception:
            logger.critical("keepalive_loop beklenmedik hata — thread sonlandı")
        finally:
            logger.debug("keepalive_loop bitti (running=%s)", self.running)

    def handle_envelope(self, env: Dict[str, Any], topic: str) -> None:
        kind = env.get("t")
        if self._is_duplicate("m:", env.get("mid")):
            return

        if kind == messages.HELLO_BACK:
            if env.get("announce"):
                return  # duyuru zarfı; katılım için HELLO zaten gönderildi
            self._on_hello_back(env)
        elif kind == messages.REJECT:
            self._on_reject(env)
        elif kind == messages.MEMBER_JOIN and env.get("nick") == self.nickname:
            self._on_member_join(env)
        elif kind == messages.MEMBERS:
            self._on_members(env)
        elif kind == messages.DATA:
            self._on_data(env)

    def _on_reject(self, env: Dict[str, Any]) -> None:
        """Host katılımı reddettiğinde el sıkışmayı anında durdur ve nedeni bildir."""
        try:
            sid = crypto.b64d(env["host_pub"])
            if self.host_pub is None or not crypto.constant_time_eq(sid, self.host_pub):
                return
            if not crypto.verify(sid, Host._reject_bytes(env), crypto.b64d(env["sig"])):
                return
        except Exception:
            return
        reason = env.get("reason", "Bağlantı host tarafından reddedildi.")
        self.last_error = reason
        self._handshake_done.set()  # Zaman aşımını beklemeden çık
        self._status(f"Reddedildi: {reason}")
        logger.warning("Katılım host tarafından reddedildi")
        if self.on_rejected:
            try:
                self.on_rejected(reason)
            except Exception:
                logger.debug("on_rejected callback hatası")

    def _on_hello_back(self, env: Dict[str, Any]) -> None:
        """Host'un onayı: proof'u çözüp nonce'u doğrula, sonra ACK gönder."""
        try:
            host_eph_pub = crypto.b64d(env["eph_pub"])
            host_id_pub = crypto.b64d(env["id_pub"])
            proof = crypto.b64d(env["proof"])
        except Exception:
            logger.debug("Bozuk HELLO_BACK zarfı")
            return

        shared = crypto.derive_shared_secret(self.eph_priv, host_eph_pub)
        session_key = crypto.derive_session_key(shared)
        try:
            recovered = crypto.aesgcm_decrypt(session_key, proof)
        except Exception:
            self.last_error = "El sıkışma doğrulaması başarısız (MITM şüphesi)"
            self._status(self.last_error)
            return
        if recovered != self.nonce:
            self.last_error = "Nonce doğrulaması başarısız"
            self._status(self.last_error)
            return

        # Host kimliğini ve 1-1 anahtarı kaydet, ACK gönder.
        transcript = env.get("transcript")
        if not isinstance(transcript, str):
            return
        try:
            if not crypto.verify(host_id_pub, transcript.encode(), crypto.b64d(env["sig"])):
                return
        except Exception:
            return
        expected_transcript = crypto.b64e(__import__("hashlib").sha256(json.dumps({
            "room": self.room_code, "nick": self.nickname,
            "host": str(env.get("host", "")),
            "client_eph": crypto.b64e(self.eph_pub),
            "client_id": crypto.b64e(self.id_pub),
            "client_nonce": crypto.b64e(self.nonce),
            "host_eph": crypto.b64e(host_eph_pub),
            "host_id": crypto.b64e(host_id_pub),
            "proof": crypto.b64e(proof),
        }, sort_keys=True, separators=(",", ":")).encode()).digest())
        if transcript != expected_transcript:
            return
        self.host_pub = host_id_pub
        self.session_key = session_key
        self.sas = sas_of(self.id_pub, host_id_pub)
        self.transcript = transcript
        if self.on_sas:
            try:
                self.on_sas(f"host: {self.sas}")
            except Exception:
                logger.debug("on_sas callback hatası")

        self._handshake_done.set()
        self._status("SAS kodunu karşılaştırıp onaylayın")

    def approve_sas(self) -> bool:
        """Kullanıcı açıkça SAS'i doğruladığında ACK gönder."""
        if not self.running or not self.session_key or not self.transcript:
            return False
        ack = messages.new_envelope(messages.HELLO_BACK_ACK, nick=self.nickname,
                                    transcript=self.transcript,
                                    sig=crypto.b64e(crypto.sign(self.id_priv, self.transcript.encode())))
        self.channel.publish(self.ctrl_topic, ack)
        return True

    def _on_member_join(self, env: Dict[str, Any]) -> None:
        """Host'un ECIES sarmalı grup anahtarını aç."""
        try:
            signer = crypto.b64d(env["host_pub"])
            if self.host_pub is None or not crypto.constant_time_eq(signer, self.host_pub):
                return
            if not crypto.verify(signer, Host._join_bytes(env), crypto.b64d(env["sig"])):
                return
            epoch = int(env["epoch"])
            if epoch < getattr(self, "_generation", 0):
                return
        except Exception:
            return
        try:
            wrap = crypto.b64d(env["wrap"])
            x_priv = crypto.ed25519_priv_to_x25519(self.id_priv)
            room_key = crypto.ecies_decrypt(x_priv, wrap)
        except Exception:
            self.last_error = "Grup anahtarı açılamadı."
            self._status(self.last_error)
            return
        self.room_key = room_key
        previous_epoch = getattr(self, "_generation", 0)
        self._generation = epoch
        if previous_epoch > 0 and epoch > previous_epoch:
            self._security_event("key_rotated", f"Grup anahtarı döndürüldü (dönem {epoch})")
        self._joined.set()
        self._status("Bağlandı")

    def _on_members(self, env: Dict[str, Any]) -> None:
        """Şifreli + host imzalı üye listesi (nick -> id_pub haritası dahil)."""
        if self.room_key is None or self.host_pub is None:
            return
        try:
            blob = crypto.b64d(env["blob"])
            raw = crypto.aesgcm_decrypt(self.room_key, blob)
            sid = crypto.b64d(env["sid"])
            sig = crypto.b64d(env["sig"])
        except Exception:
            return
        # üye listesi SADECE host imzasıyla kabul edilir (sahte harita engeli)
        if not crypto.constant_time_eq(sid, self.host_pub) or \
                not crypto.verify(self.host_pub, raw, sig):
            logger.warning("Sahte üye listesi — düşürüldü")
            return
        try:
            inner = json.loads(raw.decode("utf-8"))
        except Exception:
            return
        self.members = {n: {} for n in inner.get("names", [])}
        pubs = inner.get("pubs") or {}
        new_pubs: Dict[str, bytes] = {}
        for nick, pub_b64 in pubs.items():
            try:
                new_pubs[str(nick)] = crypto.b64d(pub_b64)
            except Exception:
                continue
        self._member_pubs = new_pubs
        self._notify_members(sorted(self.members.keys()))

    def _on_data(self, env: Dict[str, Any]) -> None:
        if self.room_key is None:
            return
        result = self._decrypt_data(env, self.room_key)
        if result is None:
            return
        payload, sid = result

        # kişi başı gelen kotası (flood/DoS)
        if not self._peer_limiter.allow("d:" + payload.sender):
            logger.warning("DATA rate limit aşıldı — zarf düşürüldü")
            return
        # replay penceresi + payload nonce tekilleştirme
        if not self._ts_fresh(payload.ts) or self._is_duplicate(
                "n:", f"{payload.sender}:{payload.nonce}"):
            logger.warning("Tekrarlanan/eski DATA — zarf düşürüldü")
            return
        if payload.kind == messages.INNER_TYPING:
            return
        # Broker kendi mesajımızı geri yansıtır; yut.
        if payload.sender == self.nickname:
            return

        # --- kimlik bağlama (impersonation savunması) ---
        is_system = payload.sender == "sistem"
        if is_system:
            # "sistem" mesajı YALNIZCA host'un imzasıyla geçerli
            if self.host_pub is None or not crypto.constant_time_eq(sid, self.host_pub):
                logger.warning("Sahte sistem mesajı — düşürüldü")
                return
        else:
            expected = self._member_pubs.get(payload.sender)
            if expected is None or not crypto.constant_time_eq(sid, expected):
                logger.warning("Takma ad taklidi (sid uyuşmuyor) — zarf düşürüldü")
                return

        self._emit_group_payload(payload)

    # ----- gönderim

    def send_chat(self, text: str):
        """Sohbet mesajını grup anahtarıyla yayınla.

        Başarıda ``msg_id`` döner, başarısızlıkta ``False``.
        """
        if self.room_key is None:
            self._status("Henüz bağlı değilsin")
            return False
        if self._send_unavailable():
            return False
        clean_text = messages.sanitize_text(text)
        if not clean_text:
            return False
        if not self.rate_limiter.allow():
            self._rate_limited()
            return False
        payload = messages.make_chat_payload(self.nickname, clean_text)
        if not self._send_data(payload, self.room_key):
            self._status("Broker yayını kabul etmedi; mesaj gönderilmedi.")
            return False
        try:
            return json.loads(payload).get("msg_id") or True
        except Exception:
            return True

    def leave(self) -> None:
        """Odadan ayrıl (BYE yayınla)."""
        if self.running and self._joined.is_set():
            try:
                bye = messages.new_envelope(messages.BYE, nick=self.nickname)
                signed = json.dumps({"t": messages.BYE, "nick": self.nickname, "mid": bye["mid"], "ts": bye["ts"]}, sort_keys=True, separators=(",", ":")).encode()
                bye["sig"] = crypto.b64e(crypto.sign(self.id_priv, signed))
                self._publish(bye)
                time.sleep(0.2)  # yayının gitmesine izin ver
            except Exception:
                logger.debug("BYE gönderme hatası")
        self.stop()

    def stop(self) -> None:
        """Oturumu ve kanalı kapat; durum değişkenlerini ve sırları sıfırla."""
        self.running = False
        self._handshake_done.set()
        self._joined.clear()
        super().stop()
        self.session_key = None
        self.room_key = None
        self.host_pub = None
        self.eph_priv = None
        self.nonce = None
        self.sas = ""
        self.transcript = None
        self.room_code = ""
        self._member_pubs.clear()
        with self._tokens_lock:
            self._seen_tokens.clear()
        self.members.clear()
