# Windows dağıtım notları

## Beta sürüm indirme

- GitHub Releases: [`v0.1.0-beta.2`](https://github.com/Talatberke/Schat/releases/tag/v0.1.0-beta.2) (`Schat.exe`, `Schat.exe.sha256`, `Schat-Windows.zip`; ayrıca Linux için `Schat-Linux-x86_64`, `Schat-Linux-x86_64.sha256`, `Schat-Linux-x86_64.tar.gz`).
- Sürüm paketleri GitHub Actions'ta Windows ve Ubuntu ortamlarında test edilip derlenir; indirilen dosyaların SHA-256 değerleri aynı sürümdeki `.sha256` yan dosyalarıyla doğrulanabilir.
- Aşağıdaki bölümlerdeki tarihsel derleme kayıtları eski sürüm notlarıdır.

## Geliştirme derlemesi

- Çıktı: `dist/Schat.exe` (PyInstaller one-file, pencere uygulaması)
- Arayüz: PySide6; koyu/açık tema dosyaları, Schat logo görselleri ve uygulama simgesi exe içine eklenir.
- Taşıma: MQTT/TLS relay. P2P bu masaüstü sürümünde etkin değildir.
- Sohbet geçmişi: varsayılan olarak kalıcı değildir; oda kapandığında oturum görünümü temizlenir.
- Eski `sc/v3` istemcileri yeni `sc/v4` odalarına katılamaz. Bir odadaki herkes güncel sürümü kullanmalıdır.

## Derleme

Windows'ta Python 3.12 ve proje bağımlılıklarıyla depo kökünde çalıştırın:

```powershell
python -m pip install -r requirements-dev.txt
python -m PyInstaller --name Schat --onefile --windowed --clean --noconfirm `
  --add-data "desktop\styles;desktop\styles" `
  --add-data "desktop\assets;desktop\assets" `
  --icon "desktop\assets\schat.ico" main.py
```

Veya aynı komutları içeren `build_exe.bat` dosyasını çalıştırın. Betik derleme sonrasında `python tools\package_release.py` ile `dist\Schat.exe.sha256` ve `dist\Schat-Windows.zip` dosyalarını üretir ve ZIP içindeki checksum'ı doğrular. Yeniden derleme öncesinde `build` ve `dist` klasörlerinin silindiğine dikkat edin; betik bunları otomatik temizler.

## Bu çalışma ağacındaki derleme

`build_exe.bat` ile `dist/Schat.exe` yeniden üretildi (49,219,705 bayt). PyInstaller arşivinde `desktop\styles\dark.qss` ve `desktop\styles\light.qss` bulundu. [SHA-256 dosyası](../dist/Schat.exe.sha256): `5e3bea214bbe012db37ae3c41d03e0a0df3485d46c162cb162f1c997cd48b216`. Tam test paketi ağ testleri dahil 51 geçti (34,63 sn).

Dağıtım paketi `dist/Schat-Windows.zip` (48,899,609 bayt) exe ile checksum dosyasını içeriyor. ZIP girdileri ve checksum eşleşmesi doğrulandı.

Bu, dağıtım adımlarını ve temel akışları doğrulayan bir geliştirme derlemesidir; kod imzalama veya kurulum sihirbazı eklenmemiştir.

## Masaüstü açılış kontrolü

Son `build_exe.bat` çıktısı Windows Dosya Gezgini'nden açıldı ve ana pencere göründü. Kullanıcı oda kurma/katılma akışında sorun olmadığını bildirdi. Konsollu tanılama derlemesinde navigasyon ve tema değiştirme de kontrol edildi.

Önceki derlemenin masaüstü açılışı ve oda akışları kontrol edilmişti. Güncel görsel tasarımın beta kontrol adımı da [`docs/beta-smoke-test.md`](beta-smoke-test.md) içine eklendi. Güncel derlemenin UI üzerinden yeniden açılış kontrolü henüz yapılamadı.

## Güncel paket ve gizlilik düzeltmeleri

`dist\Schat.exe` güncel kaynakla yeniden derlendi (51,244,325 bayt); `dist\Schat-Windows.zip` 50,935,355 bayt. Arşivde logo varlıkları, Windows simgesi ve iki tema dosyası bulunuyor. SHA-256: `9bd335841820fb1f68ab7c56a5b2d5799ff69260c01f09f62ba6b98f9f80aed2`. Bu derleme erişilebilir adları, belirgin klavye odak stillerini ve 4000 karakter yazma alanı sınırını içeriyor. Tam test paketi bu son kaynak değişikliklerinden sonra çalıştırılmadı. Dar pencere yerleşimi kullanıcı ekran görüntüsünde sorunlu; düzeltmesi sonraki toplu UI turuna ertelendi. Honeypot logları, hata ayrıntıları ve oda kapanış temizliği [gizlilik incelemesinde](privacy-security-review.md) belgeli.

## Görsel kimlik yenilemesi

Kullanıcının verdiği referanslardan koyu/açık marka görselleri ve Windows simgesi üretildi. `build_exe.bat` logo varlıklarını ve `schat.ico` simgesini pakete ekliyor. Aktif oda ekranı oda bilgileri ve katılımcıları mesaj alanından ayrı gösteriyor.

## UI yerleşim ve kontrast düzeltmeli derleme (2026-12-25)

- `dist\Schat.exe` güncel kaynakla (`.venv` Python 3.12.10 + PyInstaller 6.22.3) yeniden derlendi: **50,212,007 bayt**.
- `dist\Schat-Windows.zip`: **49,877,288 bayt** (`Schat.exe` + `Schat.exe.sha256`, checksum eşleşmesi doğrulandı).
- SHA-256: `f516dd07f11b7310aa485964b4e5a2f318c8c46b7413a0bdda72140af208ee55`.
- PyInstaller arşivinde `desktop\styles\dark.qss`, `desktop\styles\light.qss`, `app_mark.png`, `brand_dark.png`, `brand_light.png` ve `schat.ico` doğrulandı (6/6).
- Tam test paketi (canlı MQTT/TLS ağ testleri dahil): **54 geçti (56,82 sn)**.

## Güncel beta derlemesi (2026-12-26) — Aşama 0–4 tamamlama

- `build_exe.bat` ile son kaynaktan yeniden derlendi: **`dist/Schat.exe` — 53,897,633 bayt**.
- SHA-256: **`5aa174aab0df731b956c64f4fe66964b41909c71c9d10a895298c4bf681bcff7`** (`dist/Schat.exe.sha256`).
- `dist/Schat-Windows.zip`: **53,564,636 bayt** (`Schat.exe` + `Schat.exe.sha256`; ZIP içi checksum doğrulandı).
- PyInstaller arşivinde `desktop\styles\dark.qss`, `desktop\styles\light.qss`, `app_mark.png`, `brand_dark.png`, `brand_light.png` ve **gerçek ICO** `schat.ico` doğrulandı (6/6).
- Tam test paketi (canlı MQTT/TLS dahil): **68 geçti (71,87 sn)**; çevrimdışı `SKIP_NET=1`: **65 geçti, 2 atlandı (3,56 sn)**.
- Bu sürümde ilk açılış karşılama ekranı, gruplanmış ayarlar, çekirdek kaynaklı bağlantı durumu/yeniden bağlanma ve mesaj yinelenmesi koruması bulunur.
- Üstteki eski bölümler tarihsel derleme kayıtlarıdır; indirilecek güncel dosya bu bölümdeki checksum ile eşleşmelidir.
- İçerik: yatay arka plan şeritlerinin giderilmesi (`QWidget` global `background` kaldırıldı, `QLabel` şeffaf), açık tema `eyebrow` kontrast düzeltmesi, dar pencere (`820×560`) logo/sidebar taşma düzeltmesi ve boş oturum kartı hizalaması.
