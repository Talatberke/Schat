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
| Kurulumla uğraşmak istemiyorum | Hazır Windows `.exe` / `.zip` paketi, Linux için tıkla-aç tek dosya veya kaynaktan tek komutla çalıştırma |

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

```mermaid
flowchart LR
    subgraph HOST["🖥️ Host — oda kurucusu"]
        HUI["PySide6 arayüzü"]
        HCORE["Oturum + kripto<br/>X25519 · HKDF-SHA256 · AES-256-GCM"]
        HUI <--> HCORE
    end

    subgraph RELAY["☁️ MQTT/TLS relay — güvenilmeyen aktarıcı"]
        BROKER["Yalnızca şifreli zarfları taşır<br/>mesaj içeriğini göremez"]
    end

    subgraph CLIENT["💻 Katılan — istemci"]
        CUI["PySide6 arayüzü"]
        CCORE["Oturum + kripto<br/>X25519 · HKDF-SHA256 · AES-256-GCM"]
        CUI <--> CCORE
    end

    HCORE -->|"şifreli zarflar"| BROKER
    BROKER -->|"şifreli zarflar"| CCORE
    CCORE -.->|"el sıkışma + SAS onayı"| BROKER
    BROKER -.->|"el sıkışma + SAS onayı"| HCORE
    HCORE ---|"ortak AES-256 grup anahtarı · broker bilmez"| CCORE

    classDef core fill:#241538,stroke:#8e4de0,color:#ffffff,stroke-width:2px
    classDef relay fill:#2a2433,stroke:#b9a7d6,color:#ffffff
    class HCORE,CCORE core
    class BROKER relay
```

> **Okuma anahtarı:** Kalın mor kutular uç noktadaki istemcileri, kesikli çizgi el sıkışma/SAS
> akışını, düz çizgi ise AES-256-GCM ile şifrelenmiş mesaj zarflarını temsil eder. Relay
> yalnızca şifreli zarfları iletir; ortak grup anahtarı hiçbir zaman ona ulaşmaz.

### 🤝 El sıkışma akışı

```mermaid
sequenceDiagram
    autonumber
    participant K as 💻 Katılan
    participant R as ☁️ MQTT/TLS relay
    participant H as 🖥️ Host

    K->>R: HELLO · geçici X25519 pub + Ed25519 kimlik pub + nonce
    R->>H: HELLO
    H->>R: HELLO_BACK · imzalı transkript
    R->>K: HELLO_BACK
    Note over K,H: İki taraf 6 haneli SAS kodunu karşılaştırır
    K->>R: HB_ACK · SAS onayından sonra imzalı
    R->>H: HB_ACK
    H->>R: MEMBER_JOIN · grup anahtarı ECIES ile sarılı
    R->>K: MEMBER_JOIN
    Note over K,H: Ortak AES-256-GCM grup anahtarı hazır
    K->>R: DATA · AES-256-GCM şifreli mesaj
    R->>H: DATA
```

- `HELLO_BACK`, iki kimliği, geçici anahtarları, oda kodunu ve nonce'ları kapsayan imzalı
  transkripti taşır.
- Her iki taraf da SAS'i onaylamadan host grup anahtarını dağıtmaz.
- Üye ayrılınca yeni rastgele anahtar dönemi oluşturulur ve yalnızca kalan üyeler anahtarı alır.
- Bu güvenlik değişiklikleri MQTT topic protokolünü `sc/v4`'e yükseltir. `sc/v3` kullanan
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

### 📥 Hazır sürümü indir

Hazır paketler GitHub **Releases** bölümündedir:
[`v0.1.0-beta.2`](https://github.com/Talatberke/Schat/releases/tag/v0.1.0-beta.2)

| Platform | Dosya | Nasıl açılır? |
|---|---|---|
| 🪟 Windows | `Schat-Windows.zip` (içinde `Schat.exe` + `.sha256`) veya tek dosya `Schat.exe` | ZIP'i çıkarın, `Schat.exe` dosyasına çift tıklayın |
| 🐧 Linux (tıkla-aç) | `Schat-Linux-x86_64.tar.gz` | Arşivi çıkarın, `Schat-Linux-x86_64` dosyasına çift tıklayın |
| 🐧 Linux (tek dosya) | `Schat-Linux-x86_64` | `chmod +x Schat-Linux-x86_64 && ./Schat-Linux-x86_64` |

Her iki platform için `.sha256` dosyaları indirilen dosyanın bütünlüğünü doğrulamak içindir.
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

### 🧭 Katmanlar

| Katman | Konum | Ne yapar? |
|---|---|---|
| 🚀 Giriş noktası | `main.py` | PySide6 uygulamasını başlatır |
| 🪟 Masaüstü arayüzü | `desktop/` | Ekranlar, widget'lar, temalar, yazı tipi ve dışa aktarma servisleri |
| 🔐 Çekirdek | `secretchat/` | Kripto, tel protokolü, oturum mantığı ve MQTT/TLS taşıma |
| 🧪 Testler | `tests/` | Kripto, protokol, oturum, güvenlik ve arayüz testleri |
| 🛠️ Araçlar | `tools/` | El sıkışma izleme, ikon üretimi ve sürüm paketleme |
| ⚙️ CI / dağıtım | `.github/workflows/` | Test, derleme ve GitHub Release akışları |

### 🗂️ Dosya ağacı

```text
📦 Schat
├── 🚀 main.py                            # PySide6 giriş noktası
├── 🪟 desktop/
│   ├── __init__.py                       # APP_VERSION
│   ├── main.py                           # başlatma, tema + yazı tipi tercihi
│   ├── services/
│   │   ├── session_controller.py         # Qt sinyalleriyle Host/Client adaptörü, güvenlik günlüğü
│   │   ├── chat_export.py                # isteğe bağlı .txt / .json sohbet dışa aktarma
│   │   └── font_service.py               # Google Fonts katalog, indirme ve yerel önbellek
│   ├── widgets/                          # emoji seçici, toggle, mesaj aksiyonları, ikonlar, efektler
│   ├── windows/
│   │   ├── main_window.py                # uygulama penceresi ve ekranlar
│   │   └── welcome_dialog.py             # ilk açılış karşılama ve gizlilik ekranı
│   ├── styles/                           # dark.qss / light.qss
│   └── assets/                           # marka görselleri ve uygulama simgesi
├── 🔐 secretchat/
│   ├── config.py                         # broker, kod uzunluğu, zaman aşımları, medya limitleri
│   ├── crypto.py                         # X25519, HKDF, AES-GCM, ECIES, Ed25519, SAS
│   ├── messages.py                       # tel protokolü (chat / image / edit / delete)
│   ├── signaling.py                      # MQTT/TLS kanal + kuyruklu dağıtım
│   ├── room.py                           # Host/Client oturum mantığı, grup anahtarı dağıtımı
│   ├── media.py                          # fotoğraf doğrulama / yeniden boyutlandırma / base64
│   ├── nicknames.py                      # otomatik gizli rumuz üretimi
│   ├── storage.py                        # RAM modu / dosya kaydı
│   ├── stun.py                           # STUN istemcisi (P2P dış adres keşfi)
│   └── p2p.py                            # UDP hole-punching taşıma katmanı
├── 🧪 tests/                             # kripto, protokol, oturum, depolama, güvenlik ve UI testleri
├── 🛠️ tools/
│   ├── debug_handshake.py                # el sıkışma izleme aracı
│   ├── make_icons.py                     # gerçek .ico / .icns üretimi
│   └── package_release.py                # SHA-256 yan dosyası ve Windows ZIP paketi
├── ⚙️ .github/workflows/                 # build.yml, release.yml
└── 📚 docs/                              # kurulum, dağıtım ve güvenlik notları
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
