"""Protokol ve oturum katmanı testleri (ağ olmadan)."""
from __future__ import annotations

import json

from secretchat import crypto, messages
from secretchat.room import Host, Client, generate_room_code, sas_of


def test_envelope_roundtrip():
    env = messages.new_envelope(messages.HELLO, nick="ayse")
    data = messages.encode_envelope(env)
    parsed = messages.decode_envelope(data)
    assert parsed["t"] == messages.HELLO
    assert parsed["nick"] == "ayse"


def test_envelope_rejects_garbage():
    for bad in (b"", b"{", b"[]"):
        try:
            messages.decode_envelope(bad)
            ok = False
        except ValueError:
            ok = True
        assert ok


def test_base64_rejects_invalid_characters():
    import pytest
    with pytest.raises(Exception):
        crypto.b64d("%%%not-base64%%")


def test_chat_payload_has_nonce():
    payload = messages.make_chat_payload("mehmet", "selam")
    data = json.loads(payload)
    assert data["sender"] == "mehmet"
    assert data["text"] == "selam"
    assert data["nonce"]  # tekrar saldırılarına karşı rastgele


def test_room_code_shape():
    code = generate_room_code()
    assert len(code) == 5
    assert all(c in "23456789ABCDEFGHJKMNPQRSTUVWXYZ" for c in code)


def test_sas_matches_between_parties():
    priv, pub = crypto.generate_signing_keypair()
    _, pub2 = crypto.generate_signing_keypair()
    assert sas_of(pub, pub2) == sas_of(pub2, pub)


def test_full_handshake_crypto_flow():
    """Host ve client'ın gerçek el sıkışma adımlarını simüle et."""
    # 1) Katılan HELLO gönderir (geçici ECDH + kimlik + nonce)
    c_eph = crypto.generate_ecdh_keypair()
    c_id = crypto.generate_signing_keypair()
    nonce = b"\x11" * 16

    # 2) Host: paylaşılan sırrı türetir, nonce'u şifreleyip kanıtlar
    h_eph = crypto.generate_ecdh_keypair()
    h_shared = crypto.derive_shared_secret(h_eph[0], c_eph[1])
    h_session = crypto.derive_session_key(h_shared)
    proof = crypto.aesgcm_encrypt(h_session, nonce)

    # 3) Katılan: aynı sırrı türetip kanıtı çözer
    c_shared = crypto.derive_shared_secret(c_eph[0], h_eph[1])
    c_session = crypto.derive_session_key(c_shared)
    assert crypto.aesgcm_decrypt(c_session, proof) == nonce
    assert h_session == c_session

    # 4) Grup anahtarı ECIES ile sarılır ve açılır
    room_key = b"\xab" * 32
    wrap = crypto.ecies_encrypt(crypto.ed25519_pub_to_x25519(c_id[1]), room_key)
    opened = crypto.ecies_decrypt(crypto.ed25519_priv_to_x25519(c_id[0]), wrap)
    assert opened == room_key

    # 5) Grup mesajı oda anahtarıyla şifrelenir
    blob = crypto.aesgcm_encrypt(room_key, "selam".encode())
    assert crypto.aesgcm_decrypt(room_key, blob) == b"selam"


def test_duplicate_data_envelope_is_delivered_once():
    """Aynı DATA zarfı tekrar oynatıldığında mesaj yinelenmez."""
    host = Host("kurucu")
    peer_priv, peer_pub = crypto.generate_signing_keypair()
    host.room_key = b"\x7c" * 32
    host.member_pubs["ayse"] = peer_pub
    received = []
    host.on_message = lambda sender, text, system: received.append((sender, text, system))
    raw = messages.make_chat_payload("ayse", "selam").encode("utf-8")
    blob = crypto.aesgcm_encrypt(host.room_key, raw)
    env = messages.new_envelope(
        messages.DATA,
        blob=crypto.b64e(blob),
        sid=crypto.b64e(peer_pub),
        sig=crypto.b64e(crypto.sign(peer_priv, raw)),
    )
    host._on_data(env)
    host._on_data(env)
    assert received == [("ayse", "selam", False)]


def test_group_key_requires_transcript_signature_and_both_approvals():
    host = Host("kurucu")
    client_priv, client_pub = crypto.generate_signing_keypair()
    transcript = "signed-transcript"
    host.session_keys["ayse"] = b"k" * 32
    host.member_pubs["ayse"] = client_pub
    host.pending_transcripts["ayse"] = transcript
    published = []
    host.channel = type("Channel", (), {
        "connected": True,
        "publish": lambda self, topic, env: published.append(env) or True,
    })()
    ack = messages.new_envelope(messages.HELLO_BACK_ACK, nick="ayse", transcript=transcript,
                                sig=crypto.b64e(crypto.sign(client_priv, transcript.encode())))
    host._on_hb_ack(ack)
    assert "ayse" not in host.members and not published
    assert host.approve_peer("ayse", transcript)
    host._on_hb_ack(ack)
    assert "ayse" in host.members
    assert any(env["t"] == messages.MEMBER_JOIN for env in published)


def test_forged_bye_does_not_remove_member_or_rotate_key():
    host = Host("kurucu")
    priv, pub = crypto.generate_signing_keypair()
    host.members["ayse"] = {"joined": 1}
    host.member_pubs["ayse"] = pub
    old_key = host.room_key
    forged = messages.new_envelope(messages.BYE, nick="ayse", sig=crypto.b64e(b"x" * 64))
    host._on_bye(forged)
    assert "ayse" in host.members
    assert host.room_key == old_key


def test_member_departure_rotates_room_key_and_epoch():
    host = Host("kurucu")
    host.channel = type("Channel", (), {"publish": lambda *args: None})()
    priv, pub = crypto.generate_signing_keypair()
    host.members["ayse"] = {"joined": 1}
    host.member_pubs["ayse"] = pub
    old_key = host.room_key
    bye = messages.new_envelope(messages.BYE, nick="ayse")
    signed = json.dumps({"t": messages.BYE, "nick": "ayse", "mid": bye["mid"], "ts": bye["ts"]},
                        sort_keys=True, separators=(",", ":")).encode()
    bye["sig"] = crypto.b64e(crypto.sign(priv, signed))
    host._on_bye(bye)
    assert "ayse" not in host.members
    assert host.room_key != old_key
    assert host._generation == 1


def test_client_drops_sender_alias_not_bound_to_signing_key():
    client = Client("mine", "ABCDE")
    client.room_key = b"r" * 32
    _, roster_key = crypto.generate_signing_keypair()
    client._member_pubs = {"trusted": roster_key}
    other_priv, other_pub = crypto.generate_signing_keypair()
    raw = messages.make_chat_payload("trusted", "forged").encode()
    env = messages.new_envelope(messages.DATA,
        blob=crypto.b64e(crypto.aesgcm_encrypt(client.room_key, raw)),
        sid=crypto.b64e(other_pub), sig=crypto.b64e(crypto.sign(other_priv, raw)))
    seen = []
    client.on_message = lambda *args: seen.append(args)
    client._on_data(env)
    assert seen == []


def test_client_waits_for_explicit_sas_approval_before_ack():
    client = Client("ayse", "ABCDE")
    client.running = True
    sent = []
    client.channel = type("Channel", (), {"publish": lambda self, topic, env: sent.append(env)})()
    host_eph_priv, host_eph_pub = crypto.generate_ecdh_keypair()
    host_id_priv, host_id_pub = crypto.generate_signing_keypair()
    shared = crypto.derive_shared_secret(host_eph_priv, client.eph_pub)
    session = crypto.derive_session_key(shared)
    proof = crypto.aesgcm_encrypt(session, client.nonce)
    parts = {"room": client.room_code, "nick": client.nickname, "host": "host",
             "client_eph": crypto.b64e(client.eph_pub),
             "client_id": crypto.b64e(client.id_pub),
             "client_nonce": crypto.b64e(client.nonce),
             "host_eph": crypto.b64e(host_eph_pub),
             "host_id": crypto.b64e(host_id_pub), "proof": crypto.b64e(proof)}
    transcript = crypto.b64e(__import__("hashlib").sha256(
        json.dumps(parts, sort_keys=True, separators=(",", ":")).encode()).digest())
    env = messages.new_envelope(messages.HELLO_BACK, room=client.room_code,
        host="host", eph_pub=crypto.b64e(host_eph_pub), id_pub=crypto.b64e(host_id_pub),
        proof=crypto.b64e(proof), transcript=transcript,
        sig=crypto.b64e(crypto.sign(host_id_priv, transcript.encode())))
    client._on_hello_back(env)
    assert sent == []
    assert client.sas is not None and client.transcript == transcript
    assert client.approve_sas()
    assert sent[0]["t"] == messages.HELLO_BACK_ACK
    assert sent[0]["transcript"] == transcript


def test_host_send_chat_distinguishes_rate_limit_from_disconnection():
    from secretchat.security import RateLimiter

    statuses = []
    host = Host("kurucu", status_cb=statuses.append)
    published = []
    host.channel = type("Channel", (), {
        "connected": True,
        "publish": lambda self, topic, env: published.append(env) or True,
    })()
    host.rate_limiter = RateLimiter(capacity=1, fill_rate=0.01)
    assert host.send_chat("ilk")
    assert host.send_chat("ikinci") is False
    assert "Çok hızlı gönderim" in statuses[-1]
    assert "bağlantı yok" not in statuses[-1]
    assert len(published) == 1

    statuses.clear()
    offline = Host("offline", status_cb=statuses.append)
    offline.channel = type("Channel", (), {
        "connected": False,
        "publish": lambda *args: (_ for _ in ()).throw(AssertionError("offline publish")),
    })()
    assert offline.send_chat("gönderilmemeli") is False
    assert statuses[-1] == "Broker bağlantısı yok; mesaj gönderilmedi."


def test_mqtt_publish_reports_queue_acceptance():
    import threading
    from types import SimpleNamespace
    from secretchat.signaling import SignalingChannel

    class Mqtt:
        rc = 0
        def __init__(self, result=0):
            self.result = result
        def publish(self, topic, payload, qos):
            return SimpleNamespace(rc=self.result)

    channel = object.__new__(SignalingChannel)
    channel._lock = threading.Lock()
    channel._client = Mqtt(0)
    channel.connected = True
    assert channel.publish("topic", {"ok": True}) is True
    channel._client = Mqtt(4)
    assert channel.publish("topic", {"ok": True}) is False
    channel.connected = False
    assert channel.publish("topic", {"ok": True}) is False
