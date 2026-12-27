"""MQTT (TLS) sinyalleşme + relay kanalı.

Hem P2P el sıkışması hem de relay sohbet trafiği bu kanaldan geçer.
Broker yalnızca şifreli zarfları taşır; içeriği göremez (E2EE).

paho-mqtt v2 API'si kullanılır (CallbackAPIVersion.VERSION2).
"""
from __future__ import annotations

import json
import logging
import queue
import random
import socket
import ssl
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import config

logger = logging.getLogger("secretchat.signaling")

# paho-mqtt 2.x: ayrı callback API sürümü parametresi gerekiyor.
try:
    from paho.mqtt.client import CallbackAPIVersion
    from paho.mqtt.client import Client as _MqttClient
    _PAHO_V2 = True
except ImportError:  # paho 1.x fallback
    from paho.mqtt.client import Client as _MqttClient
    _PAHO_V2 = False

BROKERS: List[Tuple[str, int, bool]] = [
    (config.DEFAULT_BROKER, config.DEFAULT_PORT, True),    # TLS
    ("test.mosquitto.org", 8883, True),                    # TLS
    (config.WS_BROKER, config.WS_PORT, True),              # TLS (WSS)
]
if config.CUSTOM_BROKER:
    BROKERS.insert(0, (config.CUSTOM_BROKER, config.CUSTOM_BROKER_PORT, True))

StatusCb = Optional[Callable[[str], None]]
StateCb = Optional[Callable[[str, str], None]]  # (state, detail)
MessageCb = Optional[Callable[[str, bytes], None]]  # (topic, payload)

STATE_CONNECTING = "connecting"
STATE_CONNECTED = "connected"
STATE_RECONNECTING = "reconnecting"
STATE_DISCONNECTED = "disconnected"
RECONNECT_BACKOFF = (1.0, 2.0, 4.0, 8.0, 16.0, 30.0)


class SignalingChannel:
    """TLS'li MQTT kanalı; topic'lere abone olur, zarf yayınlar."""

    def __init__(self, status_cb: StatusCb = None, topics: Tuple[str, ...] = (),
                 state_cb: StateCb = None, reconnect: bool = True,
                 backoff: Tuple[float, ...] = RECONNECT_BACKOFF):
        self.status_cb = status_cb
        self.state_cb = state_cb
        self.reconnect = reconnect
        self.backoff = backoff
        self.topics = list(topics)
        self._client = None
        self._lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._connected = threading.Event()
        self._intentional_stop = threading.Event()
        self._suppressed_clients: set[int] = set()
        self._reconnect_thread: Optional[threading.Thread] = None
        self.broker_index = random.randrange(len(BROKERS))
        self.connected = False
        self.state = STATE_DISCONNECTED
        self._broker: Optional[Tuple[str, int, bool]] = None
        # Gelen zarflar paho'nun ağ thread'ini BLOKLAMADAN işlenir:
        # on_message sınırlı kuyruğa (bounded queue) ekler, worker thread dağıtır (DoS koruması).
        self._inbox: "queue.Queue[Tuple[str, bytes]]" = queue.Queue(maxsize=config.MAX_INBOX_SIZE)
        self._dispatch_stop = threading.Event()
        self._dispatch_thread = threading.Thread(
            target=self._dispatch_loop, daemon=True)
        self._dispatch_thread.start()

    # ------------------------------------------------------------- lifecycle

    def _make_client(self):
        if _PAHO_V2:
            client = _MqttClient(CallbackAPIVersion.VERSION2,
                                 client_id="sc-" + uuid.uuid4().hex[:10])
        else:
            client = _MqttClient(client_id="sc-" + uuid.uuid4().hex[:10])
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.on_publish = lambda *a, **k: None
        return client

    def start(self, timeout: float = 8.0) -> bool:
        """Broker'lara sırayla bağlanmayı dener; biri tutarsa True döner.

        `_preferred_broker` özelliği ayarlanmışsa o index ilk sıraya alınır;
        bu sayede ön-bağlantı probe'undan gelen kazanan broker direkt denenir,
        soğuk başlatma broker keşif döngüsü atlanır.
        """
        preferred = getattr(self, "_preferred_broker", None)
        all_indices = list(range(self.broker_index, len(BROKERS))) + list(range(0, self.broker_index))

        if preferred is not None and 0 <= preferred < len(BROKERS):
            # Tercih edilen index'i en öne al; kalanlar mevcut rotasyon sırasında
            order = [preferred] + [i for i in all_indices if i != preferred]
        else:
            order = all_indices

        total = len(order)
        for attempt, idx in enumerate(order, start=1):
            host, port, tls = BROKERS[idx]
            if self._try_connect(
                host,
                port,
                tls,
                timeout,
                state=STATE_CONNECTING,
                attempt_label=f"broker {attempt}/{total}",
            ):
                self.broker_index = idx
                return True
        self._set_state(STATE_DISCONNECTED, "tüm broker denemeleri başarısız")
        return False

    def _suppress_client(self, client: Any) -> None:
        if client is None:
            return
        try:
            setattr(client, "_schat_failed_attempt", True)
        except Exception:
            pass
        with self._lock:
            self._suppressed_clients.add(id(client))

    def _is_suppressed_client(self, client: Any) -> bool:
        if client is None:
            return False
        if getattr(client, "_schat_failed_attempt", False):
            return True
        with self._lock:
            return id(client) in self._suppressed_clients

    def _clear_suppressed_client(self, client: Any) -> None:
        if client is None:
            return
        with self._lock:
            self._suppressed_clients.discard(id(client))

    def _try_connect(self, host: str, port: int, tls: bool, timeout: float,
                     state: str = STATE_CONNECTING,
                     attempt_label: str = "") -> bool:
        detail = f"{attempt_label} ({host}:{port})" if attempt_label else f"{host}:{port}"
        self._set_state(state, detail)
        client = self._make_client()
        try:
            if config.CUSTOM_BROKER and host == config.CUSTOM_BROKER \
                    and config.CUSTOM_BROKER_USERNAME:
                client.username_pw_set(config.CUSTOM_BROKER_USERNAME,
                                       config.CUSTOM_BROKER_PASSWORD)
            if tls:
                ctx = ssl.create_default_context()
                # Herkese açık broker'lar sertifika zinciri sorunları çıkarabilir;
                # E2EE tasarımı yüzünden bu güvenlik kritik değildir (mesajlar
                # zaten şifreli). Yine de sertifika doğrulaması aktif.
                client.tls_set_context(ctx)
                client.tls_insecure_set(False)
            client.connect(host, port, keepalive=30)
            with self._lock:
                self._broker = (host, port, tls)
            client.loop_start()
            if not self._connected.wait(timeout):
                self._suppress_client(client)
                with self._lock:
                    self._broker = None
                try:
                    client.loop_stop()
                    client.disconnect()
                except Exception:
                    pass
                self._clear_suppressed_client(client)
                return False
            with self._lock:
                self._client = client
                self.connected = True
            return True
        except Exception:
            self._suppress_client(client)
            self._set_status("Sinyalleşme sunucusuna bağlanılamadı.")
            try:
                client.loop_stop()
                client.disconnect()
            except Exception:
                pass
            self._clear_suppressed_client(client)
            return False

    def stop(self) -> None:
        """Kanalı kapat."""
        self._intentional_stop.set()
        self._dispatch_stop.set()
        with self._lock:
            client = self._client
            self._client = None
            self.connected = False
            self._broker = None
        self._set_state(STATE_DISCONNECTED, "kapatıldı")
        reconnect_thread = self._reconnect_thread
        if reconnect_thread is not None and reconnect_thread is not threading.current_thread():
            reconnect_thread.join(timeout=1.0)
        if client is not None:
            try:
                client.disconnect()
                client.loop_stop()
            except Exception:
                pass
        self._connected.clear()
        self.on_message = None
        self.topics.clear()
        if self._dispatch_thread is not threading.current_thread():
            self._dispatch_thread.join(timeout=1.0)
        while True:
            try:
                self._inbox.get_nowait()
            except queue.Empty:
                break

    # ------------------------------------------------------------- callbacks

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        if getattr(reason_code, "is_failure", False):
            self._set_status(f"broker reddetti: {reason_code}")
            return
        for topic in self.topics:
            try:
                client.subscribe(topic, qos=1)
            except Exception:
                pass
        self._connected.set()
        self._set_status("broker'a bağlandı")
        with self._lock:
            broker = self._broker
        self._set_state(STATE_CONNECTED, f"{broker[0]}:{broker[1]}" if broker else "broker")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        if self._is_suppressed_client(client):
            return
        with self._lock:
            if client is not None and self._client is not None and client is not self._client:
                return  # eski istemcinin geç kalan kesilme olayı
            was_connected = self.connected
            self.connected = False
        self._connected.clear()
        if self._intentional_stop.is_set():
            self._set_state(STATE_DISCONNECTED, "kapatıldı")
            return
        self._set_status("broker bağlantısı kesildi")
        if was_connected and self.reconnect and self._spawn_reconnect():
            return
        self._set_state(STATE_DISCONNECTED, "bağlantı kesildi")

    def _spawn_reconnect(self) -> bool:
        with self._lock:
            if self._intentional_stop.is_set():
                return False
            if self._reconnect_thread is not None and self._reconnect_thread.is_alive():
                return True
            self._reconnect_thread = threading.Thread(
                target=self._reconnect_loop, name="schat-reconnect", daemon=True
            )
            self._reconnect_thread.start()
            return True

    def _reconnect_loop(self) -> None:
        """Beklenmeyen kopmada üstel geri çekilmeyle yeniden bağlan."""
        for delay in self.backoff:
            if self._intentional_stop.wait(delay):
                return
            with self._lock:
                old_client = self._client
                self._client = None
                self.connected = False
                broker = self._broker or BROKERS[self.broker_index]
            if old_client is not None:
                try:
                    old_client.loop_stop()
                    old_client.disconnect()
                except Exception:
                    pass
            self._set_state(STATE_RECONNECTING, f"yeniden denenecek ({delay:.0f} sn)")
            if self._try_connect(broker[0], broker[1], broker[2], timeout=6.0,
                                 state=STATE_RECONNECTING):
                self._set_status("Bağlantı yeniden kuruldu.")
                return
        self._set_state(STATE_DISCONNECTED, "yeniden bağlanılamadı")

    def _on_message(self, client, userdata, msg):
        # Ağ thread'inde asla ağır çalışma yapma; sınırlı kuyruğa at ve dön.
        try:
            self._inbox.put_nowait((msg.topic, msg.payload))
        except queue.Full:
            logger.warning("Sinyalleşme gelen kutusu dolu (%d)! Paket düşürüldü.", config.MAX_INBOX_SIZE)

    def _dispatch_loop(self) -> None:
        """Gelen zarfları paho thread'i dışında dağıtan worker."""
        while not self._dispatch_stop.is_set():
            try:
                topic, payload = self._inbox.get(timeout=0.25)
            except queue.Empty:
                continue
            if self.on_message:
                try:
                    self.on_message(topic, payload)
                except Exception:
                    logger.debug("Zarf dağıtımında hata")

    # ------------------------------------------------------------- pub / sub

    def set_topics(self, topics: Tuple[str, ...]) -> None:
        """Bağlantı sonrası abonelik listesini değiştir."""
        self.topics = list(topics)
        with self._lock:
            client = self._client
        if client is not None and self.connected:
            for topic in self.topics:
                try:
                    client.subscribe(topic, qos=1)
                except Exception:
                    logger.debug("Topic abone hatası")

    def publish(self, topic: str, payload: Dict[str, Any] | bytes) -> bool:
        """QoS 1 yayını yerel MQTT istemcisi kuyruğa aldıysa True döndür."""
        with self._lock:
            client = self._client
            connected = self.connected
        if client is None or not connected:
            return False
        data = payload if isinstance(payload, bytes) else json.dumps(
            payload, separators=(",", ":")).encode("utf-8")
        try:
            # QoS 1: broker onayı için paho zaten yeniden dener. Network
            # thread'inden çağrılabileceğimiz için BEKLEMEYIZ (deadlock riski).
            info = client.publish(topic, data, qos=1)
            return getattr(info, "rc", 1) == 0
        except Exception:
            logger.debug("Yayınlama hatası")
            return False

    # ------------------------------------------------------------- misc

    on_message: MessageCb = None

    def _set_status(self, text: str) -> None:
        if self.status_cb:
            try:
                self.status_cb(text)
            except Exception:
                pass

    def _set_state(self, state: str, detail: str) -> None:
        with self._state_lock:
            self.state = state
        if self.state_cb:
            try:
                self.state_cb(state, detail)
            except Exception:
                logger.debug("bağlantı durumu callback hatası")


def topic_for(code: str, suffix: str) -> str:
    """Oda kodundan topic üret.

    Güvenlik: kod sıkı doğrulamadan geçmeden topic ÜRETİLMEZ — aksi hâlde
    MQTT joker karakterleri (`+`, `#`) ile başka tüm odaların topic'lerine
    abone olunabilir (broken access control / topic enjeksiyonu).
    """
    from . import messages  # yerel import: döngüsel import önleme
    ok, reason = messages.validate_room_code(code)
    if not ok:
        raise ValueError(f"geçersiz oda kodu: {reason}")
    if suffix not in ("data", "ctrl"):
        raise ValueError("geçersiz topic son eki")
    return f"{config.SIGNAL_PREFIX}{reason}/{suffix}"
