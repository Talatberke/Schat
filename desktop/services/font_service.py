"""Google Fonts katalog, indirme ve yerel önbellek servisi (UI'dan bağımsız)."""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QFontDatabase


logger = logging.getLogger(__name__)

GOOGLE_FONTS_METADATA_URL = "https://fonts.google.com/metadata/fonts"
GOOGLE_FONTS_CSS2_URL = "https://fonts.googleapis.com/css2"

DEFAULT_FONT_FAMILY = "Segoe UI"
SYSTEM_FONTS = frozenset({
    "Segoe UI",
    "Arial",
    "Calibri",
    "Consolas",
    "Courier New",
    "Georgia",
    "Helvetica",
    "Helvetica Neue",
    "Liberation Sans",
    "SF Pro Text",
    "Tahoma",
    "Times New Roman",
    "Trebuchet MS",
    "Verdana",
})
POPULAR_FONTS = (
    "Segoe UI",
    "Inter",
    "Roboto",
    "Open Sans",
    "Lato",
    "Noto Sans",
    "Source Sans 3",
    "Space Grotesk",
    "JetBrains Mono",
)

# PySide6'nın QFontDatabase.addApplicationFont ile güvenilir yükleyebileceği
# TTF/OTF URL'lerini yakalamak için eski masaüstü User-Agent listesi kullanılır.
_TTF_USER_AGENTS = (
    "Mozilla/5.0 (Windows NT 6.1; rv:24.0) Gecko/20100101 Firefox/24.0",
    "Mozilla/5.0 (Macintosh; U; Intel Mac OS X 10_6_8; en-us) AppleWebKit/533.21.1 (KHTML, like Gecko) Version/5.0.5 Safari/533.21.1",
    "Schat/0.1",
)
_SAFE_DIR_RE = re.compile(r"[^a-zA-Z0-9_-]+")
_CSS_URL_RE = re.compile(
    r"""url\(\s*['"]?(https://[^'")\s]+\.(?:ttf|otf)(?:\?[^'")\s]*)?)['"]?\s*\)""",
    re.IGNORECASE,
)

HttpGet = Callable[[str, dict[str, str], float], bytes]


def _default_http_get(url: str, headers: dict[str, str], timeout: float) -> bytes:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return resp.read()


def default_cache_dir() -> Path:
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    root = Path(base) if base else Path.home() / ".schat"
    return root / "fonts"


def _slug(family: str) -> str:
    cleaned = _SAFE_DIR_RE.sub("_", family.strip()).strip("_").lower()
    return cleaned or "font"


def _format_error_reason(exc: BaseException) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, urllib.error.URLError):
        return str(exc.reason or "ağ hatası")
    return str(exc) or exc.__class__.__name__


class FontService:
    """Google Fonts kataloğunu ve indirilen font dosyalarını önbellekte yönetir."""

    def __init__(
        self,
        cache_dir: Path | None = None,
        http_get: HttpGet | None = None,
    ) -> None:
        self.cache_dir = Path(cache_dir) if cache_dir is not None else default_cache_dir()
        self._http_get: HttpGet = http_get or _default_http_get
        self._catalog_file = self.cache_dir / "catalog.json"

    @staticmethod
    def is_system_font(family: str) -> bool:
        """Ailenin yerel sistemde zaten kurulu olup olmadığını kontrol eder."""
        cleaned = family.strip()
        if not cleaned:
            return True
        if cleaned in SYSTEM_FONTS:
            return True
        try:
            installed = {name.lower() for name in QFontDatabase.families()}
            return cleaned.lower() in installed
        except Exception:
            return False

    def cached_families(self) -> list[str]:
        """Önbellekte TTF/OTF dosyası bulunan aile klasörlerini döndürür."""
        if not self.cache_dir.exists():
            return []
        families: list[str] = []
        for entry in sorted(self.cache_dir.iterdir()):
            if entry.is_dir() and any(
                f.suffix.lower() in {".ttf", ".otf"} for f in entry.iterdir()
            ):
                meta = entry / "meta.json"
                if meta.exists():
                    try:
                        data = json.loads(meta.read_text(encoding="utf-8"))
                        name = str(data.get("family", "")).strip()
                        if name:
                            families.append(name)
                            continue
                    except Exception:
                        pass
                families.append(entry.name.replace("_", " ").title())
        return families

    def list_catalog(self, *, fetch_remote: bool = False, timeout: float = 6.0) -> list[str]:
        """Google Fonts listesini önbellekten veya ağdan döndürür.

        Başarısız olursa önbellekteki katalog, o da yoksa popüler/sistem listesi döner.
        """
        if fetch_remote:
            try:
                raw = self._http_get(
                    GOOGLE_FONTS_METADATA_URL,
                    {"User-Agent": "Schat/0.1"},
                    timeout,
                )
                text = raw.decode("utf-8", errors="ignore")
                if text.startswith(")]}'"):
                    text = text.split("\n", 1)[1] if "\n" in text else ""
                data = json.loads(text)
                items = data.get("familyMetadataList", [])
                names = sorted(
                    {
                        str(item.get("family", "")).strip()
                        for item in items
                        if isinstance(item, dict) and str(item.get("family", "")).strip()
                    }
                )
                if names:
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    self._catalog_file.write_text(
                        json.dumps(names, ensure_ascii=False),
                        encoding="utf-8",
                    )
                    return names
            except Exception as exc:
                logger.warning("Google Fonts kataloğu alınamadı: %s", _format_error_reason(exc))

        if self._catalog_file.exists():
            try:
                cached = json.loads(self._catalog_file.read_text(encoding="utf-8"))
                if isinstance(cached, list) and cached:
                    return [str(x) for x in cached if str(x).strip()]
            except Exception:
                pass

        return list(POPULAR_FONTS)

    def cached_font_files(self, family: str) -> list[Path]:
        folder = self.cache_dir / _slug(family)
        if not folder.exists():
            return []
        return sorted(
            f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in {".ttf", ".otf"}
        )

    def _fetch_css_font_urls(self, family: str, timeout: float) -> tuple[list[str], str]:
        """Google Fonts CSS2 API'den TTF/OTF URL'lerini çözer; (urls, last_error) döner."""
        encoded_name = urllib.parse.quote_plus(family)
        # Önce 400/700 ağırlıklarını dene; tek ağırlıklı fontlar HTTP 400 döndürürse yalın adı dene.
        css_urls = (
            f"{GOOGLE_FONTS_CSS2_URL}?family={encoded_name}:wght@400;700",
            f"{GOOGLE_FONTS_CSS2_URL}?family={encoded_name}",
        )
        last_error = ""
        for css_url in css_urls:
            for ua in _TTF_USER_AGENTS:
                try:
                    css_bytes = self._http_get(css_url, {"User-Agent": ua}, timeout)
                except Exception as exc:
                    last_error = _format_error_reason(exc)
                    logger.warning("Google Fonts CSS isteği başarısız (%s): %s", css_url, last_error)
                    # HTTP 400 geldiyse farklı UA yerine bir sonraki CSS URL formatını dene.
                    if isinstance(exc, urllib.error.HTTPError) and exc.code == 400:
                        break
                    # Bağlantı/çevrimdışı hatasında gereksiz tekrar yapma.
                    if isinstance(exc, (OSError, urllib.error.URLError)) and not isinstance(exc, urllib.error.HTTPError):
                        return [], last_error
                    continue

                css_text = css_bytes.decode("utf-8", errors="ignore")
                urls = list(dict.fromkeys(_CSS_URL_RE.findall(css_text)))[:2]
                if urls:
                    return urls, ""
                last_error = "TTF/OTF font bağlantısı bulunamadı"
                logger.warning("Google Fonts CSS yanıtında TTF/OTF bulunamadı (%s, UA=%s)", css_url, ua)
        return [], last_error

    def download_family(self, family: str, *, timeout: float = 10.0) -> list[Path]:
        """Aileyi Google Fonts CSS2 API üzerinden indirip önbelleğe kaydeder."""
        cleaned = family.strip()
        if not cleaned:
            raise ValueError("Yazı tipi adı boş olamaz.")

        existing = self.cached_font_files(cleaned)
        if existing:
            return existing

        urls, last_error = self._fetch_css_font_urls(cleaned, timeout)
        if not urls:
            suffix = f" ({last_error})" if last_error else ""
            raise RuntimeError(f"Yazı tipi indirilemedi; mevcut yazı tipi korundu.{suffix}")

        folder = self.cache_dir / _slug(cleaned)
        folder.mkdir(parents=True, exist_ok=True)
        saved: list[Path] = []
        try:
            for index, font_url in enumerate(urls):
                data = self._http_get(font_url, {"User-Agent": _TTF_USER_AGENTS[0]}, timeout)
                if len(data) < 64:
                    raise RuntimeError("Geçersiz font verisi.")
                parsed_path = urllib.parse.urlparse(font_url).path.lower()
                ext = ".otf" if parsed_path.endswith(".otf") else ".ttf"
                target = folder / f"{_slug(cleaned)}_{index}{ext}"
                target.write_bytes(data)
                saved.append(target)
            (folder / "meta.json").write_text(
                json.dumps({"family": cleaned}, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception as exc:
            reason = _format_error_reason(exc)
            logger.warning("Google Fonts dosya indirme hatası (%s): %s", cleaned, reason)
            for path in saved:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
            raise RuntimeError(
                f"Yazı tipi indirilemedi; mevcut yazı tipi korundu. ({reason})"
            ) from exc
        return saved

    def load_family(self, family: str) -> str:
        """Önbellekteki font dosyalarını Qt'ye kaydeder; gerçek aile adını döner."""
        cleaned = family.strip()
        if not cleaned or cleaned == DEFAULT_FONT_FAMILY:
            return cleaned or DEFAULT_FONT_FAMILY

        files = self.cached_font_files(cleaned)
        if not files:
            return cleaned

        loaded_name = cleaned
        for path in files:
            font_id = QFontDatabase.addApplicationFont(str(path))
            if font_id >= 0:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    loaded_name = families[0]
        return loaded_name
