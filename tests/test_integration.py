"""Uçtan uca entegrasyon testi: gerçek broker üzerinden iki oturum.

Yavaş olabilir (ağ I/O); sadece internet varken anlamlıdır.
Çalıştırma:  python -m pytest tests/test_integration.py -q -s
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

import pytest
from PIL import Image

from secretchat import media
from secretchat.room import Client, Host

pytestmark = pytest.mark.skipif(
    __import__("os").environ.get("SKIP_NET") == "1",
    reason="SKIP_NET=1 ile ağ testleri atlandı")


def _wait_chat(side, expected_text, timeout=30.0):
    """Beklenen metin gelene kadar gelen mesajları topla."""
    got = threading.Event()
    box = {"messages": []}

    def cb(sender, text, system):
        box["messages"].append((sender, text, system))
        if text == expected_text:
            got.set()

    side.on_message = cb
    return got, box


@pytest.mark.timeout(90)
def test_host_client_chat_roundtrip():
    host = Host("kurucu")
    def approve_host(peer_label):
        nick, _, _sas = peer_label.partition(": ")
        transcript = host.pending_transcripts.get(nick)
        if transcript:
            host.approve_peer(nick, transcript)
    host.on_sas = approve_host
    assert host.start(), "host broker'a bağlanamadı"

    client = Client("katilan", host.room_code)
    client.on_sas = lambda _label: client.approve_sas()
    assert client.start(), "client broker'a bağlanamadı"
    assert client.wait_joined(30), "el sıkışma/grup anahtarı tamamlanmadı"

    got_at_host, at_host = _wait_chat(host, "selam kurucu")
    got_at_client, at_client = _wait_chat(client, "selam katilan")

    # client -> host
    client.send_chat("selam kurucu")
    # host -> client
    host.send_chat("selam katilan")

    assert got_at_host.wait(30), f"host mesajı alamadı: {at_host['messages']}"
    sender, text, system = next(m for m in at_host["messages"]
                                if m[1] == "selam kurucu")
    assert sender == "katilan" and not system

    assert got_at_client.wait(30), f"client mesajı alamadı: {at_client['messages']}"
    sender, text, system = next(m for m in at_client["messages"]
                                if m[1] == "selam katilan")
    assert sender == "kurucu" and not system

    # SAS iki tarafta aynı olmalı
    assert host.pending_sas.get("katilan") == client.sas

    client.leave()
    host.stop()


@pytest.mark.timeout(90)
def test_image_and_sas_roundtrip(tmp_path: Path):
    """Canlı broker'da SAS eşitliği ve uçtan uca fotoğraf paylaşımı."""
    host = Host("kurucu")
    host.on_sas = lambda label: host.approve_peer(
        label.partition(": ")[0], host.pending_transcripts.get(label.partition(": ")[0])
    )
    assert host.start(), "host broker'a bağlanamadı"

    client = Client("katilan", host.room_code)
    client.on_sas = lambda _label: client.approve_sas()
    assert client.start(), "client broker'a bağlanamadı"
    assert client.wait_joined(30), "el sıkışma/grup anahtarı tamamlanmadı"
    assert host.pending_sas.get("katilan") == client.sas

    got = threading.Event()
    received = {}

    def on_image(sender, image_b64, caption):
        received.update(sender=sender, image_b64=image_b64, caption=caption)
        got.set()

    host.on_image = on_image

    picture = tmp_path / "gasli.png"
    Image.new("RGB", (24, 16), (120, 80, 200)).save(picture)
    prepared = media.prepare_image(str(picture), "gizli fotoğraf")
    image_b64 = str(prepared["b64"])
    assert client.send_image(image_b64, str(prepared["caption"]),
                             int(prepared["w"]), int(prepared["h"]))

    assert got.wait(30), "host fotoğrafı alamadı"
    assert received["sender"] == "katilan"
    assert received["caption"] == "gizli fotoğraf"
    assert received["image_b64"] == image_b64

    client.leave()
    host.stop()


@pytest.mark.timeout(60)
def test_wrong_code_fails_cleanly():
    client = Client("ghost", "ZZZZZ")
    assert client.start()
    assert not client.wait_joined(15), "yanlış kodla oda bulunmamalıydı"
    client.stop()
