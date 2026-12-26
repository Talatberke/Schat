"""Publish a tagged GitHub Release with the verified Windows build assets.

Usage: set GITHUB_PERSONAL_ACCESS_TOKEN, then
    python tools/publish_release.py v0.1.0-beta.1
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
REPO = "Talatberke/Schat"


def api(method: str, url: str, token: str, data: bytes | None = None,
        content_type: str = "application/json") -> dict:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "schat-release",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if data is not None:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    tag = sys.argv[1] if len(sys.argv) > 1 else "v0.1.0-beta.1"
    token = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token:
        print("GITHUB_PERSONAL_ACCESS_TOKEN gerekli", file=sys.stderr)
        return 1

    sha256 = (DIST / "Schat.exe.sha256").read_text(encoding="ascii").strip()
    body = (
        "Schat Windows beta derlemesi (PySide6). Kod imzasızdır; taşınabilir `.exe`/`.zip` olarak sunulur.\n\n"
        "### Doğrulama\n"
        f"`Schat.exe` SHA-256: `{sha256}`\n\n"
        "- Tam test paketi: 68 geçti (canlı MQTT/TLS dahil).\n"
        "- PyInstaller arşivinde iki QSS teması, marka görselleri ve gerçek ICO simgesi doğrulandı.\n"
        "- İlk açılış karşılama ekranı, gruplanmış ayarlar, çekirdek kaynaklı bağlantı durumu/yeniden bağlanma.\n\n"
        "Linux ve macOS paketleri hedef işletim sistemlerinde doğrulama bekliyor; P2P bu sürümde etkin değildir."
    )
    try:
        release = api("GET", f"https://api.github.com/repos/{REPO}/releases/tags/{tag}", token)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        release = api(
            "POST",
            f"https://api.github.com/repos/{REPO}/releases",
            token,
            json.dumps({
                "tag_name": tag,
                "name": f"Schat {tag}",
                "body": body,
                "draft": False,
                "prerelease": True,
            }).encode("utf-8"),
        )
    upload_url = release["upload_url"].split("{", 1)[0]
    existing = {asset["name"] for asset in release.get("assets", [])}
    for name in ("Schat.exe", "Schat.exe.sha256", "Schat-Windows.zip"):
        if name in existing:
            print(f"already uploaded {name}")
            continue
        path = DIST / name
        data = path.read_bytes()
        api("POST", f"{upload_url}?name={name}", token, data,
            content_type="application/octet-stream")
        print(f"uploaded {name} ({len(data)} bytes)")
    print("release:", release["html_url"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
