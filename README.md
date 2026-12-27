# 🔐 Schat

**Yapay zeka desteğiyle geliştirilmiş**, hesap gerektirmeyen, uçtan uca şifreli (E2EE)
masaüstü sohbet uygulaması.

Farklı şehirlerdeki / ağlardaki kullanıcıların **modemden port açmadan**, **VPN kurmadan**,
uçtan uca şifreli sohbet etmesini sağlar.

> 🤖 **Yapay zeka desteği:** Bu proje; kod geliştirme, arayüz tasarımı, test yazımı ve
> dokümantasyon süreçlerinde yapay zeka araçlarından destek alınarak hazırlanmıştır.
> Ayrıntılar için [Yapay Zeka Desteği](#yapay-zeka-desteği) bölümüne bakın.

> Aktarıcı sunucular (broker) yalnızca **şifreli zarfları** taşır; mesaj içeriklerini
> asla göremez. Kayıt kapalıyken mesajlar yalnızca RAM'de tutulur.

---

## Neden Schat?

| İhtiyaç | Schat ne sağlar? |
|---|---|
| Hesap, telefon numarası veya e-posta vermek istemiyorum | Kayıt ekranı yoktur; uygulamayı açar açmaz oda kurar veya koda katılırsınız |
| Modem ayarı, port yönlendirme veya VPN ile uğraşmak istemiyorum | Yalnızca çalışan bir internet bağlantısı yeterlidir |
| Mesajlarımı sunucu görmesin | Uçtan uca şifreleme; relay sunucusu yalnızca şifreli zarfları taşır |
| Araya girilme (MITM) riskine karşı güvence istiyorum | İki tarafta aynı görünen 6 haneli SAS kodunu karşılaştırıp onaylarsınız |
| Sohbet geçmişim cihazda kazara kalsın istemiyorum | Mesajlar varsayılan olarak yalnızca RAM'de tutulur; dışa aktarma yalnızca siz isterseniz çalışır |
| Sade, modern ve erişilebilir bir arayüz istiyorum | Koyu/açık tema, emoji paneli, fotoğraf paylaşımı, yazı tipi ayarları ve klavyeyle kullanılabilir kontroller |
| Kurulumla uğraşmak istemiyorum | Hazır Windows `.exe` / `.zip` paketi veya kaynaktan tek komutla çalıştırma |

Kısacası Schat; **hesap açmadan, sunucuya güvenmeden ve teknik ağ ayarlarıyla uğraşmadan**
özel bir görüşme yapmak isteyen kullanıcılar için tasarlanmıştır.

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
| Emoji paneli | Yazma alanındaki düğmeden açılan, kategorili ve aranabilir emoji seçici; emoji imlecin olduğu yere eklenir |
| Mesaj işlemleri | Kendi metin mesajını düzenleme/silme; mesaj üzerine gelince beliren ikonlar ve sağ tık menüsü (Kopyala/Düzenle/Sil); değişiklikler E2EE ile odaya yayınlanır |
| Güvenlik durumu | Canlı oturum özeti ve yalnızca RAM'de tutulan anlık güvenlik günlüğü (SAS onayı, katılım/ayrılma, anahtar rotasyonu) |
| Sohbeti dışa aktarma | İsteğe bağlı olarak `.txt` veya `.json` dosyasına kaydetme; otomatik kayıt yapılmaz, yalnızca kullanıcı başlatırsa çalışır |
| Ayarlar | Koyu/açık tema, 12–18 px yazı tipi boyutu, Google Fonts kataloğundan yazı tipi seçimi (yerel önbellek + çevrimdışı geri dönüş) ve erişilebilir toggle anahtarları |
| Görünüm | Schat mor/siyah görsel kimliği; koyu/açık tema ve yazı tipi tercihi cihazda saklanır |
| Hakkında | Sürüm rozeti, uygulamanın nasıl çalıştığına dair özet, GitHub ve sürüm notları bağlantıları |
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

Oda oluşturma/katılma, SAS doğrulama, metin ve fotoğraf paylaşımı, emoji paneli, mesaj düzenleme/silme/kopyalama, sohbeti `.txt`/`.json` olarak dışa aktarma, katılımcı listesi, bağlantı durumu (bağlanıyor/bağlandı/yeniden bağlanıyor/kesildi), ilk açılış karşılama ekranı, canlı güvenlik özeti ve anlık güvenlik günlüğü, tema/bildirim/gizlilik/yazı tipi ayarları ve Hakkında sayfası arayüze bağlandı. P2P taşıma yolu henüz etkin değildir; çekirdekten okunan bağlantı yolu MQTT/TLS relay olarak gösterilir.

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
  __init__.py            # APP_VERSION
  main.py                # uygulama başlatma, tema ve yazı tipi tercihi
  services/session_controller.py # Qt sinyalleriyle Host/Client adaptörü, güvenlik günlüğü
  services/chat_export.py        # isteğe bağlı .txt/.json sohbet dışa aktarma
  services/font_service.py       # Google Fonts katalog, indirme ve yerel önbellek
  widgets/               # emoji seçici, toggle anahtarı, mesaj aksiyonları, ikonlar, efektler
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
tests/                   # kripto, protokol, oturum, depolama, güvenlik ve arayüz testleri
tools/debug_handshake.py # el sıkışma izleme aracı
tools/make_icons.py      # gerçek .ico/.icns üretimi
tools/package_release.py # SHA-256 yan dosyası ve Windows ZIP paketi
```

## Yapay Zeka Desteği

Bu proje **yapay zeka desteğiyle** geliştirilmiştir. Yapay zeka araçları; PySide6 arayüzünün
tasarlanması ve kodlanması, kripto ve oturum akışının gözden geçirilmesi, hata ayıklama,
otomatik testlerin yazılması, koyu/açık QSS temaları, erişilebilirlik kontrolleri ve bu README
dahil dokümantasyonun hazırlanmasında yardımcı olarak kullanılmıştır.

Yapay zeka çıktıları doğrudan yayına alınmadan önce:

- Her değişiklik otomatik testlerle (`pytest`) doğrulanır.
- Güvenlik açısından kritik varsayımlar (kripto protokolü, anahtar dağıtımı, SAS akışı) insan
  tarafından gözden geçirilir.
- Nihai sorumluluk proje sahibindedir; bağımsız bir güvenlik denetimi henüz yapılmamıştır.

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
- **Yapay zeka desteği:** Proje yapay zeka araçlarının desteğiyle geliştirilmiştir; kod ve
  güvenlik iddiaları bağımsız bir denetimden geçmemiştir. Kritik veriler için tek başına
  güvenlik garantisi olarak değerlendirilmemelidir.
- **Dışa aktarma ve Google Fonts:** Sohbeti dışa aktarmak dosyayı seçtiğiniz konuma düz metin
  olarak yazar; bu dosyanın güvenliğinden kullanıcı sorumludur. Google Fonts'tan yazı tipi
  seçildiğinde yalnızca o işlem için Google sunucularına ağ isteği yapılır; indirilen yazı
  tipleri cihazda önbelleğe alınır. Çevrimdışıyken sistem yazı tipi kullanılır.
