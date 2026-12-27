# Schat — Linux & macOS Uyumluluk Planı

> **Tarih:** 2026-12-27
> **Hedef:** Mevcut Windows davranışını ve testlerini bozmadan (`81 passed, 3 skipped`), Schat'ı Linux ve macOS'ta güvenilir şekilde çalıştırmak ve paketlemek.
> **Kapsam:** Bu dosya yalnızca Linux/macOS uyumluluğunu ve paketleme/CI adımlarını planlar; `plan.md` ve `plan-istepler.md` dosyalarına dokunulmaz.
> **Önerilen sıra:** Aşama 1 (kritik paketleme hatası) → Aşama 2 (font/görünüm uyumu) → Aşama 3 (Linux sistem bağımlılıkları) → Aşama 4 (CI/CD macOS matrisi) → Aşama 5 (doğrulama ve dokümantasyon).

---

## Temel ilkeler (uygulamayı bozmama kuralları)

1. **Windows davranışı değişmeyecek:** Windows'ta varsayılan font (`Segoe UI`), ikon (`schat.ico`), `Schat.exe` ve `Schat-Windows.zip` çıktıları aynen korunur.
2. **Küçük ve cerrahi değişiklikler:** Yalnızca platform farkı yaratan noktalara dokunulur; çekirdek kripto, MQTT ve UI mantığı değiştirilmez.
3. **Her aşamadan sonra doğrulama:** Windows'ta `SKIP_NET=1 QT_QPA_PLATFORM=offscreen pytest tests -q` yeşil kalmalı.
4. **Mevcut `git status` değişiklikleriyle uyum:** Halihazırda çalışma ağacında bekleyen değişiklikler (`font_service.py`, `chat_export.py`, `widgets/*`, `main_window.py`) üzerine dikkatle uygulanır; gereksiz refactor yapılmaz.

---

## Özet tablo

| Aşama | Konu | Öncelik | Risk | Ana dosyalar |
|---|---|---|---|---|
| 1 | macOS `Schat.app` paketleme hatası (`IsADirectoryError`) | Yüksek (bug) | Düşük | `tools/package_release.py`, `build_exe.sh`, `tests/test_package_release.py` |
| 2 | Platforma uygun varsayılan font ve fallback | Orta | Düşük | `desktop/services/font_service.py`, `desktop/main.py`, `desktop/windows/main_window.py`, `desktop/styles/*.qss` |
| 3 | Linux/macOS build ve çalışma zamanı bağımlılıkları | Orta | Düşük | `build_exe.sh`, `Schat.spec`, `docs/install-guide.md` |
| 4 | CI matrisine `macos-latest` eklenmesi | Yüksek | Düşük | `.github/workflows/build.yml`, (opsiyonel) `.github/workflows/release.yml` |
| 5 | Doğrulama ve elle smoke test | Yüksek | — | WSL Ubuntu, GitHub Actions, gerçek macOS/Linux |

---

## Aşama 1 — macOS `Schat.app` paketleme hatasını düzelt

### Mevcut sorun
- `tools/package_release.py` içindeki `else` dalı:
  ```python
  binaries = [p for p in (DIST / "Schat", DIST / "Schat.app") if p.exists()]
  ```
- macOS'ta PyInstaller `--windowed` modu `dist/Schat.app` adlı bir **dizin (app bundle)** üretir.
- `sha256(path)` doğrudan `path.open("rb")` çağırdığı için `IsADirectoryError` fırlatır ve `./build_exe.sh` adım `[4/4]`'te çöker.

### Planlanan değişiklik
- `tools/package_release.py`:
  - `sys.platform == "win32"`: Mevcut davranış **hiç değiştirilmez** (`Schat.exe`, `Schat.exe.sha256`, `Schat-Windows.zip`).
  - `sys.platform == "darwin"`:
    - `dist/Schat.app` varsa dizin olduğu kontrol edilir; `ditto` veya `zipfile` ile `dist/Schat-macOS.zip` arşivine paketlenir ve arşiv için `dist/Schat-macOS.zip.sha256` üretilir.
    - (Dizin yerine tek dosya `dist/Schat` varsa mevcut tek dosya `.sha256` davranışı korunur.)
  - `linux` / diğer POSIX:
    - `dist/Schat` tek dosyası için `dist/Schat.sha256` üretilir; isteğe bağlı olarak `dist/Schat-Linux.tar.gz` veya mevcut düz ikili korunur.
- `build_exe.sh`:
  - Son satırdaki başarı mesajı üretilen gerçek dosya adlarıyla (`Schat-macOS.zip` / `Schat.sha256`) eşleştirilir.
  - PyInstaller'ın `--add-data "desktop/styles:desktop/styles"` ve `--add-data "desktop/assets:desktop/assets"` ayarları Linux/macOS'ta `:` ayırıcısı kullandığı için doğrudur, korunur.
- **Test:** `tests/test_package_release.py` (yeni, küçük birim test):
  - `tmp_path` üzerinde sahte `Schat.app` klasörü ve sahte `Schat` dosyası ile `IsADirectoryError` olmadan paketleme ve SHA-256 doğrulaması test edilir.

### Kabul kriteri
- `Schat.app` bir dizinken `tools/package_release.py` sıfır hatayla çalışır ve geçerli `.zip` + `.sha256` üretir.
- Windows çıktıları ve `Schat-Windows.zip` doğrulaması değişmez.

---

## Aşama 2 — Platforma uygun varsayılan font ve fallback

### Mevcut durum
- `"Segoe UI"` şu dosyalarda sabit yazılı:
  - `desktop/services/font_service.py` (`DEFAULT_FONT_FAMILY = "Segoe UI"`)
  - `desktop/main.py` (`f'QWidget {{ font-family: "{safe_family}", "Segoe UI"; ... }}'`)
  - `desktop/windows/main_window.py` (`font-family: "{safe_family}", "Segoe UI"`)
  - `desktop/styles/dark.qss` ve `desktop/styles/light.qss`
- Linux ve macOS'ta uygulama çökmez, ancak `"Segoe UI"` kurulu olmadığı için Qt sistem fallback'ine düşer. Ayarlar ekranındaki açıklama metni de Windows odaklıdır.

### Planlanan değişiklik
- `desktop/services/font_service.py`:
  - Küçük bir yardımcı: `default_font_family()` (veya `sys.platform` bazlı `DEFAULT_FONT_FAMILY`):
    - `win32` → `"Segoe UI"` (mevcut davranış birebir aynı)
    - `darwin` → `"-apple-system"` veya `"SF Pro Text"` / `"Helvetica Neue"`
    - Linux/diğer → `"Noto Sans"` / `"DejaVu Sans"` / `"Sans Serif"` (veya `QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont).family()`)
  - `SYSTEM_FONTS` listesine yaygın Linux/macOS fontları (`Noto Sans`, `DejaVu Sans`, `Ubuntu`, `Cantarell`, `Liberation Sans`) eklenir.
- `desktop/main.py` ve `desktop/windows/main_window.py`:
  - Sabit `"Segoe UI"` yerine `DEFAULT_FONT_FAMILY` kullanılır ve stil kuralı güvenli bir fallback zinciri üretir:
    - Örnek: `font-family: "{safe_family}", "{DEFAULT_FONT_FAMILY}", sans-serif;`
- `desktop/styles/dark.qss` ve `desktop/styles/light.qss`:
  - `font-family: "Segoe UI";` satırı `font-family: "Segoe UI", "SF Pro Text", "Noto Sans", "DejaVu Sans", sans-serif;` şeklinde güncellenir.
- **Test:** `tests/test_font_service.py` güncellenir:
  - Mevcut testlerin tamamı geçer; ek olarak farklı `sys.platform` değerleri için geçerli varsayılan font döndüğü doğrulanır.

### Kabul kriteri
- Windows'ta görünüm değişmez (`Segoe UI`).
- Linux ve macOS'ta kullanıcı herhangi bir font indirmese bile okunaklı, doğal sistem fontu seçilir.

---

## Aşama 3 — Linux/macOS çalışma zamanı ve PyInstaller uyumluluğu

### Kontrol edilecek noktalar
1. **`PySide6.QtSvg` paketleme:**
   - `desktop/widgets/icons.py` `PySide6.QtSvg.QSvgRenderer` kullanıyor.
   - `build_exe.sh` içinde PyInstaller çalıştıktan sonra üretilen ikilinin `QtSvg` modülünü gerçekten içerip içermediği doğrulanmalı (gerekirse `--hidden-import PySide6.QtSvg` eklenir).
2. **Linux sistem kütüphaneleri:**
   - Headless/X11 Linux ortamlarında `PySide6` için şu paketler gerekebilir:
     - `libxcb-cursor0`, `libegl1`, `libgl1`, `libxkbcommon0`, `libdbus-1-3`, `libfontconfig1`
   - Emojilerin renkli görünmesi için (opsiyonel): `fonts-noto-color-emoji`.
3. **`Schat.spec` dosyası:**
   - Şu an `icon=['desktop/assets/schat.ico']` Windows'a sabit.
   - `build_exe.sh` zaten spec dosyasını kullanmadığı için acil risk yok; istenirse `Schat.spec` içinde `sys.platform` kontrolüyle `ico` / `icns` ayrımı yapılır veya sadece Windows için olduğu yorum satırıyla belirtilir.
4. **Dosya izinleri ve yollar:**
   - `build_exe.sh` çalıştırılabilir iznine (`chmod +x build_exe.sh` / git filemode) sahip olduğundan emin olunur.
   - `docs/install-guide.md` içine Linux (`apt` bağımlılıkları + `chmod +x Schat`) ve macOS (ilk açılışta Gatekeeper uyarısı / `xattr -cr Schat.app`) kısa kurulum notları eklenir.

---

## Aşama 4 — GitHub Actions CI matrisine macOS eklenmesi

### Mevcut durum
- `.github/workflows/build.yml` sadece `[windows-latest, ubuntu-24.04]` çalıştırıyor.
- `macos-latest` runner yok; bu nedenle macOS'taki sorunlar ancak kullanıcı denediğinde fark ediliyor.

### Planlanan değişiklik
- `.github/workflows/build.yml`:
  - `os` matrisine `macos-latest` eklenir:
    ```yaml
    os: [windows-latest, ubuntu-24.04, macos-latest]
    ```
  - Test adımına `QT_QPA_PLATFORM: offscreen` eklenir (Linux ve macOS headless runner'larda Qt testleri için güvenli).
  - Ubuntu runner'ında gerekirse Qt sistem kütüphaneleri (`libxcb-cursor0` vb.) `apt-get` ile kurulur.
  - macOS için build adımı:
    ```yaml
    - name: Build macOS executable
      if: runner.os == 'macOS'
      run: ./build_exe.sh
    ```
  - `Upload build artifacts` adımındaki `path` listesine `dist/Schat-macOS.zip` ve `dist/Schat-macOS.zip.sha256` eklenir.
- `.github/workflows/release.yml` (opsiyonel, bu planın ilk turunda şart değil):
  - Önce `build.yml`'de Linux ve macOS artefact'larının birkaç kez yeşil olduğu görüldükten sonra `release.yml`'ye Linux/macOS eklenir.

### Kabul kriteri
- `build.yml` her 3 işletim sisteminde (`windows-latest`, `ubuntu-24.04`, `macos-latest`) testleri ve derlemeyi yeşil tamamlar.

---

## Aşama 5 — Doğrulama ve smoke test kontrol listesi

### Otomatik testler
- [ ] Windows: `SKIP_NET=1 QT_QPA_PLATFORM=offscreen pytest tests -q` → tüm testler geçer.
- [ ] Linux (WSL Ubuntu'da `python3.14-venv` kurularak veya CI `ubuntu-24.04`):
  - [ ] `SKIP_NET=1 QT_QPA_PLATFORM=offscreen pytest tests -q`
  - [ ] `./build_exe.sh` → `dist/Schat` ve `dist/Schat.sha256` oluşur.
- [ ] macOS (CI `macos-latest`):
  - [ ] `SKIP_NET=1 QT_QPA_PLATFORM=offscreen pytest tests -q`
  - [ ] `./build_exe.sh` → `dist/Schat-macOS.zip` ve `dist/Schat-macOS.zip.sha256` oluşur.

### Elle arayüz kontrolü (her hedef işletim sisteminde en az 1 kez)
- [ ] Uygulama açılır, karşılama ekranı ve koyu/açık tema düzgün görünür.
- [ ] SVG ikonlar (sol menü, emoji/kamera, mesaj aksiyonları) keskin render edilir (`QtSvg` doğrulaması).
- [ ] Ayarlar → yazı tipi boyutu ve Google Fonts indirme/önbellek çalışır (`QStandardPaths`).
- [ ] Emoji seçici açılır ve emoji eklenebilir.
- [ ] Oda oluşturma / katılma (en az bir başka cihaz veya pencereyle) ve mesaj gönderme çalışır.
- [ ] Fotoğraf seçme (`QFileDialog`) ve sohbeti `.txt`/`.json` dışa aktarma çalışır.
- [ ] Panoya kopyalama (oda kodu / mesaj) çalışır.

---

## Kapsam dışı (bilinçli olarak sonraya bırakılanlar)
- macOS Developer ID kod imzalama ve notarization (ücretli Apple hesabı gerektirir).
- Linux için AppImage / Flatpak / `.deb` paketleme.
- P2P bağlantısı ve TURN sunucusu.
- `python-version` yükseltmesi (CI'da sabit `3.12.8` korunur; WSL'deki Python 3.14 ile uyumluluk ayrıca takip edilir).
