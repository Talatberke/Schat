# Schat Değişiklik Günlüğü

## 0.1.0-beta.2 — 2026-12-27

### Eklenenler
- Sohbet ekranında emoji paneli: kategoriler, arama ve imlecin olduğu yere ekleme.
- Mesaj üzerine gelince beliren Düzenle/Sil ikonları ve sağ tık menüsü (Kopyala/Düzenle/Sil).
- Sohbeti isteğe bağlı olarak `.txt` veya `.json` biçiminde dışa aktarma.
- Güvenlik durumu sayfası: canlı oturum özeti ve yalnızca RAM'de tutulan anlık güvenlik günlüğü.
- Ayarlar: 12–18 px yazı tipi boyutu, Google Fonts kataloğundan yazı tipi seçimi (yerel önbellek ve çevrimdışı geri dönüş) ve erişilebilir toggle anahtarları.
- Hakkında sayfası: sürüm rozeti, çalışma özeti, GitHub ve sürüm notları bağlantıları.
- README: "Neden Schat?" tanıtımı, Mermaid mimari ve el sıkışma şemaları, görsel proje haritası ve "Yapay Zeka Desteği" açıklaması.
- Linux için tek dosyalık çalıştırılabilir `Schat-Linux-x86_64` ve çift tıklayarak açılabilen `Schat-Linux-x86_64.tar.gz` sürüm paketi.

### Düzeltilenler
- Oda oluştururken ilk broker denemesi başarısız olduğunda geçici olarak görünen yanıltıcı "Bağlantı kesildi" durumu giderildi.
- Broker bağlantı denemeleri arasında durum `connecting` kalır; deneme sırası ayrıntıda gösterilir ve varsayılan zaman aşımı kısaltıldı.
- Aynı bağlantı durumunun art arda iki kez arayüze iletilmesi engellendi.

### Testler
- Emoji paneli, sohbet dışa aktarma, yazı tipi servisi, güvenlik günlüğü, Hakkında sayfası ve broker yedekleme akışı için yeni birim/arayüz testleri eklendi.

## 0.1.0-beta.1 — 2026-12-25

İlk Windows PySide6 geliştirme/beta paketi.

### Eklenenler
- PySide6 masaüstü arayüzü (`desktop/`) ve gizlilik odaklı 7 öğeli navigasyon (Aktif oturumlar, Yeni oda oluştur, Odaya katıl, Güvenlik durumu, Bağlantı durumu, Ayarlar, Hakkında).
- `SessionController` ile çekirdek/UI ayrımı ve Qt sinyalli arka plan işlemleri.
- Oda oluşturma, oda koduyla katılma, SAS doğrulama akışı, metin/fotoğraf paylaşımı, kendi mesajını düzenleme/silme ve katılımcı listesi.
- Koyu ve açık QSS temaları, Schat marka görselleri ve gerçek Windows/macOS uygulama simgeleri (`schat.ico`, `schat.icns`).
- İlk açılış karşılama ve gizlilik bilgilendirme ekranı (`WelcomeDialog`).
- Ayarlar ekranında gruplanmış görünüm, bildirim (içerik gizleme dahil) ve gizlilik seçenekleri.
- Çekirdekten gelen bağlantı durumu (bağlanıyor/bağlandı/yeniden bağlanıyor/bağlantı kesildi) ve taşıma yolu gösterimi; beklenmeyen kopmada üstel geri çekilmeyle yeniden bağlanma.
- Tekrarlanan mesaj kimliğinin arayüzde iki kez gösterilmesini engelleyen koruma.
- `tools/make_icons.py`, `tools/package_release.py`, düzeltilmiş CI (`build.yml`) ve sürüm yayın akışı (`release.yml`).
- Varsayılan RAM tabanlı geçici oturum davranışı; kapanışta mesaj görünümü ve oda durumu temizliği.
- `dist/Schat.exe`, `dist/Schat-Windows.zip` ve `dist/Schat.exe.sha256` paketleme çıktıları.
- Otomatik testler: çekirdek, protokol, kripto, depolama, honeypot, `SessionController`, Aşama 6 yerleşim/sınır ve canlı MQTT/TLS testleri.

### Düzeltilenler
- Host'un kendi sistem mesajı relay yankısının üye olmayan gönderici gibi loglanması düzeltildi.
- Tuzak oda kodları bağlantı kurulmadan önce reddediliyor.
- `QWidget` genel `background` kuralı kaldırılıp `QLabel` şeffaf yapılarak yatay arka plan şeritleri giderildi.
- Açık temada `eyebrow` kontrastı WCAG AA (`≥4.5:1`) seviyesine yükseltildi.
- `820×560` dar pencerede sidebar logo/nav/gizlilik kartı taşması ve boş oturum kartındaki aşırı aralıklar giderildi.
- `build_exe.sh` betiğine eksik `desktop/assets`, macOS için gerçek `.icns` simgesi, çalıştırılabilir izin ve SHA-256 yan dosyası üretimi eklendi.
- `build_exe.bat` artık derleme sonrası `Schat.exe.sha256` ve `Schat-Windows.zip` paketini otomatik oluşturuyor.
- CI iş akışı `SecretChat` yerine `Schat` adıyla, tema/varlık verileri ve simgeyle derleyip yapıtları yüklüyor.

### Bilinen sınırlamalar
- Mesaj taşıması bu sürümde MQTT/TLS relay üzerindendir; P2P etkin değildir.
- Windows derlemesi kod imzasızdır; kurulum sihirbazı yerine taşınabilir `.exe`/`.zip` sunulmaktadır.
- Linux ve macOS paketleme/imzalama süreçleri hedef işletim sistemlerinde henüz doğrulanmamıştır.
- Bağımsız güvenlik denetimi henüz yapılmamıştır.
