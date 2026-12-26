# 🔐 Schat

Farklı şehirlerdeki / ağlardaki kullanıcıların **modemden port açmadan**, **VPN kurmadan**,
uçtan uca şifreli (E2EE) sohbet etmesini sağlayan masaüstü uygulaması.

> Aktarıcı sunucular (broker) yalnızca **şifreli zarfları** taşır; mesaj içeriklerini
> asla göremez. Kayıt kapalıyken mesajlar yalnızca RAM'de tutulur.

---

## Özellikler

| Özellik | Nasıl |
|---|---|
| Ağ bağlantısı | TLS'li MQTT relay; mevcut PySide6 sürümünde P2P etkin değil |
| Oda Kur / Katıl | "Oda Kur" → 5 haneli kısa kod (örn. `3K7QX`), karşı taraf kodu yapıştırır |
| E2EE | X25519 (ECDH) el sıkışma → HKDF-SHA256 → AES-256-GCM |
| MITM kontrolü | 6 haneli SAS doğrulama kodu (iki tarafta aynı görünür) |
| Grup sohbeti | Host, grup anahtarını her üyeye ECIES ile sarıp dağıtır |
| Gizlilik | Mesajlar varsayılan RAM'de; kalıcı sohbet arşivi yok |
| Gizli rumuz | Kullanıcı adı boş bırakılırsa otomatik `sıfat nesne sayı` rumuzu (örn. `mavi bulut 1923`) |
| Fotoğraf gönderimi | JPEG/PNG/GIF/WebP/BMP seçimi, E2EE şifreli aktarım ve balon içi önizleme |
| Mesaj işlemleri | Kendi metin mesajını düzenleme/silme; E2EE ile odaya yayınlama |
| Görünüm | Schat mor/siyah görsel kimliği; koyu/açık tema tercihi cihazda saklanır |
| Oturum | Aktif katılımcılar ve relay durumu; geçmiş görüşme listesi yok |
| Modern GUI | PySide6 masaüstü arayüzü, Windows/Linux/macOS hedefi |

## Mimari

```
┌─────────────┐   şifreli zarflar   ┌──────────────────┐   şifreli zarflar   ┌─────────────┐
│   Host GUI  │ ───────────────────▶│  MQTT broker(TLS)│───────────────────▶ │  Client GUI │
│             │◀─────────────────── │  (aktarıcı; içerik│◀────────────────── │             │
└─────────────┘                     │   GÖREMEZ)        │                    └─────────────┘
     │        X25519 el sıkışma     └──────────────────┘        X25519 el sıkışma │
     └───────────────────────────────────────────────────────────────────────────┘
                    Ortak AES-256 anahtarı (HKDF) — broker bilmez
```

**El sıkışma akışı**

1. **Katılan → Host:** `HELLO` — geçici X25519 pub + Ed25519 kimlik pub + nonce
2. **Host → Katılan:** `HELLO_BACK` — iki kimlik, geçici anahtarlar, oda kodu ve nonce'ları kapsayan imzalı transkript
3. **Katılan → Host:** Kullanıcı SAS'i açıkça onayladıktan sonra transkripte imzalı `HB_ACK`
4. **Host → Katılan:** `MEMBER_JOIN` — grup anahtarı, katılanın kimlik pub'ıyla ECIES sarmalı
5. **Herkes:** `DATA` — grup anahtarıyla AES-256-GCM şifreli sohbet

Her iki taraf da SAS'i onaylamadan host grup anahtarını dağıtmaz. Üye ayrılınca yeni
rastgele anahtar dönemi oluşturulur ve yalnızca kalan üyeler anahtarı alır.
Bu güvenlik değişiklikleri MQTT topic protokolünü `sc/v4`'e yükseltir. `sc/v3` kullanan
eski istemciler güncel odaları görmez; bütün katılımcılar güncel sürüme geçmelidir.

## Kurulum (kaynaktan)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### PySide6 masaüstü uygulaması

PySide6 arayüz geçişini çalıştırmak için:

```powershell
.\.venv\Scripts\python.exe -m desktop.main
```

Oda oluşturma/katılma, SAS doğrulama, metin ve fotoğraf paylaşımı, mesaj düzenleme/silme, katılımcı listesi, bağlantı durumu (bağlanıyor/bağlandı/yeniden bağlanıyor/kesildi), ilk açılış karşılama ekranı ve gruplanmış tema/bildirim/gizlilik ayarları arayüze bağlandı. P2P taşıma yolu henüz etkin değildir; çekirdekten okunan bağlantı yolu MQTT/TLS relay olarak gösterilir.

Gereksinim: Python 3.12 (`requirements-lock.txt` ile kilitlidir; `Pillow` fotoğraf önizlemeleri için)

## .exe / tek dosya derleme

```bash
# Windows
build_exe.bat          # → dist\Schat.exe, dist\Schat.exe.sha256, dist\Schat-Windows.zip

# Linux / macOS
chmod +x build_exe.sh && ./build_exe.sh   # → dist/Schat (Linux), dist/Schat.app (macOS) + .sha256
```

Çıkan tek dosyayı herkese dağıtabilirsiniz; karşı taraf Python kurmadan çift tıklar.
Hazır Windows beta paketi: [`v0.1.0-beta.1`](https://github.com/Talatberke/Schat/releases/tag/v0.1.0-beta.1).
Windows derlemesi ve dağıtım bilgileri için [`docs/windows-release.md`](docs/windows-release.md),
diğer platformlar ve kaldırma adımları için [`docs/install-guide.md`](docs/install-guide.md) dosyalarına bakın.

## Kullanım

1. **Yeni oda oluştur** ekranından oda açın ve kodu karşı tarafla paylaşın.
2. Karşı taraf kodu ve isteğe bağlı takma adını **Odaya katıl** ekranına girsin.
3. İki taraf da 6 haneli **SAS güvenlik kodunu** karşılaştırsın; host katılımı onaylasın.
4. Mesajlar varsayılan olarak bellekte kalır; oturum kapanınca görünüm temizlenir.

## Testler

```bash
python -m pytest tests -q            # tamamı (ağ testi dahil, ~1 dk)
SKIP_NET=1 python -m pytest tests -q # yalnızca çevrimdışı birim testler
```

Bağımlılıklar `requirements.txt` ve `requirements-dev.txt` içinde sabitlenmiştir.
Windows derlemesinde Python 3.12 ve bu dosyalardaki bağımlılıkları kullanın.

## Proje yapısı

```
main.py                  # PySide6 giriş noktası
desktop/
  main.py                # uygulama başlatma ve tema tercihi
  services/session_controller.py # Qt sinyalleriyle Host/Client adaptörü
  windows/main_window.py # uygulama penceresi ve ekranlar
  windows/welcome_dialog.py # ilk açılış karşılama ve gizlilik ekranı
  styles/                # koyu/açık QSS temaları
  assets/                # Schat marka görselleri ve uygulama simgesi
secretchat/
  config.py              # sabitler (broker, kod uzunluğu, zaman aşımları, medya limitleri)
  crypto.py              # X25519, HKDF, AES-GCM, ECIES, Ed25519, SAS
  messages.py            # tel protokolü (JSON zarfları: chat/image/edit/delete)
  signaling.py           # MQTT/TLS kanal + kuyruklu dağıtım
  stun.py                # STUN istemcisi (P2P dış adres keşfi)
  p2p.py                 # UDP hole-punching taşıma katmanı
  room.py                # Host/Client oturum mantığı, grup anahtarı dağıtımı
  storage.py             # RAM modu / dosya kaydı
  media.py               # fotoğraf doğrulama/yeniden boyutlandırma/base64
  nicknames.py           # otomatik gizli rumuz üretimi
tests/                   # kripto, protokol, oturum, depolama ve güvenlik testleri
tools/debug_handshake.py # el sıkışma izleme aracı
tools/make_icons.py      # gerçek .ico/.icns üretimi
tools/package_release.py # SHA-256 yan dosyası ve Windows ZIP paketi
```

## Sınırlar ve notlar

- **Post-quantum değil**: X25519 kuantum bilgisayarlara karşı değildir (ulusal ölçekte
  tehdit değildir, ama not edilmeli).
- **Mesaj ileri gizliliği (PFS)**: geçici el sıkışma anahtarları oturum sonunda RAM'den
  silinir ve her katılma/ayrılmada grup anahtarı yenilenir. Sürekli çift ratchet yoktur;
  aynı üyelik dönemindeki eski mesajlar sonraki bir anahtar sızıntısıyla açılabilir.
- Herkese açık MQTT broker'lar oda kodunu/topic'i, takma adları, zamanlamayı ve paket
  boyutlarını görebilir. Kendi TLS broker'ınızı `SCHAT_MQTT_BROKER`, `SCHAT_MQTT_PORT`,
  `SCHAT_MQTT_USERNAME`, `SCHAT_MQTT_PASSWORD` ortam değişkenleriyle yapılandırın;
  kullanıcı adı/parolayı kaynağa veya paylaşılan yapılandırmaya koymayın.
- Tuzak oda kodları katılma denemesinde loglanır ve oda bulunamadı yanıtı verilir.
- Uygulama şu anda TLS'li MQTT relay üzerinden iletişim kurar. STUN/UDP modülleri
  kaynakta bulunsa da yeni masaüstü akışında P2P taşıması etkin değildir.
