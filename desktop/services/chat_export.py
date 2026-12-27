"""İsteğe bağlı yerel sohbet dışa aktarma servisi (UI'dan bağımsız)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any


def _normalize_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for rec in records:
        is_image = bool(rec.get("image_b64")) or rec.get("type") == "image"
        entry: dict[str, Any] = {
            "sender": "Sen" if rec.get("mine") else str(rec.get("sender", "")),
            "mine": bool(rec.get("mine")),
            "type": "image" if is_image else ("system" if rec.get("system") else "text"),
            "edited": bool(rec.get("edited", False)),
            "deleted": bool(rec.get("deleted", False)),
        }
        if is_image:
            entry["caption"] = str(rec.get("caption", "") or "")
        else:
            entry["text"] = str(rec.get("text", "") or "")
        normalized.append(entry)
    return normalized


def format_as_text(
    room_code: str,
    records: list[dict[str, Any]],
    *,
    exported_at: datetime | None = None,
) -> str:
    """Mesajları okunabilir düz metin (.txt) biçimine dönüştürür."""
    stamp = (exported_at or datetime.now()).strftime("%Y-%m-%d %H:%M")
    lines = [f"Schat — Oda {room_code} · {stamp}", ""]
    for item in _normalize_records(records):
        flags: list[str] = []
        if item["edited"]:
            flags.append("[Düzenlendi]")
        if item["deleted"]:
            flags.append("[Silindi]")
        suffix = f" {' '.join(flags)}" if flags else ""
        if item["type"] == "image":
            caption = item.get("caption", "").strip()
            body = f"[Fotoğraf] {caption}".strip() if caption else "[Fotoğraf]"
        else:
            body = item.get("text", "")
        lines.append(f"{item['sender']}: {body}{suffix}")
    return "\n".join(lines).rstrip() + "\n"


def format_as_json(
    room_code: str,
    records: list[dict[str, Any]],
    *,
    exported_at: datetime | None = None,
) -> str:
    """Mesajları yapılandırılmış JSON (.json) biçimine dönüştürür (base64 gömmez)."""
    stamp = (exported_at or datetime.now()).isoformat(timespec="seconds")
    payload = {
        "room_code": room_code,
        "exported_at": stamp,
        "messages": _normalize_records(records),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def export_messages(
    path: str | Path,
    room_code: str,
    records: list[dict[str, Any]],
    *,
    fmt: str | None = None,
    exported_at: datetime | None = None,
) -> str:
    """Mesajları seçilen yerel dosyaya yazar. İçerik/yol döndürmez; yalnızca biçimi döner."""
    if not records:
        raise ValueError("Kaydedilecek mesaj yok.")
    target = Path(path)
    chosen = (fmt or target.suffix.lstrip(".")).lower()
    if chosen == "json":
        content = format_as_json(room_code, records, exported_at=exported_at)
        used = "json"
    else:
        content = format_as_text(room_code, records, exported_at=exported_at)
        used = "txt"
    try:
        target.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise OSError("Sohbet kaydedilemedi. Lütfen başka bir konum seçin.") from exc
    return used
