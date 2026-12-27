"""İstek 6: isteğe bağlı sohbet dışa aktarma testleri."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from desktop.services import chat_export
from desktop.windows.main_window import MainWindow


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


SAMPLE_RECORDS = [
    {"sender": "berke", "text": "Merhaba!", "mine": True, "system": False, "edited": True},
    {"sender": "ayse", "text": "Selam", "mine": False, "system": False},
    {
        "sender": "ayse",
        "text": "",
        "mine": False,
        "system": False,
        "image_b64": "AAAA",
        "caption": "Manzara",
    },
]


def test_format_as_text_and_json_exclude_binary() -> None:
    stamp = datetime(2026, 12, 26, 18, 10)
    txt = chat_export.format_as_text("HRQ93", SAMPLE_RECORDS, exported_at=stamp)
    assert "Schat — Oda HRQ93 · 2026-12-26 18:10" in txt
    assert "Sen: Merhaba! [Düzenlendi]" in txt
    assert "ayse: Selam" in txt
    assert "ayse: [Fotoğraf] Manzara" in txt
    assert "AAAA" not in txt

    raw_json = chat_export.format_as_json("HRQ93", SAMPLE_RECORDS, exported_at=stamp)
    data = json.loads(raw_json)
    assert data["room_code"] == "HRQ93"
    assert len(data["messages"]) == 3
    assert data["messages"][2]["type"] == "image"
    assert data["messages"][2]["caption"] == "Manzara"
    assert "image_b64" not in raw_json
    assert "AAAA" not in raw_json


def test_export_empty_records_rejected(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        chat_export.export_messages(tmp_path / "bos.txt", "ABCDE", [])


def test_export_error_hides_raw_path(tmp_path: Path) -> None:
    target = tmp_path / "nonexistent_dir" / "chat.txt"
    with pytest.raises(OSError) as exc_info:
        chat_export.export_messages(target, "ABCDE", SAMPLE_RECORDS)
    assert str(tmp_path) not in str(exc_info.value)


def test_ui_export_flow_cancel_and_no_log_leak(monkeypatch, tmp_path: Path) -> None:
    app = _app()
    win = MainWindow(theme_name="dark")
    assert win.export_chat_button.isEnabled() is False

    win._on_session_started("HRQ93", True)
    win._add_message("berke", "Çok gizli mesaj 12345", msg_id="m1", mine=True)
    assert win.export_chat_button.isEnabled() is True

    # Kullanıcı uyarıyı reddederse hiçbir dosya yazılmaz
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_k: QMessageBox.StandardButton.No)
    called_dialog = {"value": False}
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *_a, **_k: (called_dialog.__setitem__("value", True) or ("", "")),
    )
    win._export_chat()
    assert called_dialog["value"] is False

    # Kullanıcı onaylayıp dosya seçerse kayıt yapılır; güvenlik günlüğüne yol/içerik sızmaz
    out_file = tmp_path / "gizli_yol_sohbet.txt"
    monkeypatch.setattr(QMessageBox, "warning", lambda *_a, **_k: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        lambda *_a, **_k: (str(out_file), "Düz metin (*.txt)"),
    )
    win._export_chat()
    assert out_file.exists()
    assert "Çok gizli mesaj 12345" in out_file.read_text(encoding="utf-8")
    assert win.statusBar().currentMessage() == "Sohbet kaydedildi."

    log_dump = " ".join(entry["text"] for entry in win.session_controller.security_log)
    assert "Sohbet dışa aktarıldı" in log_dump
    assert str(out_file) not in log_dump
    assert "gizli_yol_sohbet" not in log_dump
    assert "Çok gizli mesaj 12345" not in log_dump
    win.close()
    app.processEvents()
