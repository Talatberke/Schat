# Schat — Ürün ve Geliştirme Planı

> Bu dosya, projeye ara verildiğinde kaldığımız yeri kaybetmeden devam edebilmek için ana yol haritasıdır. Her oturum sonunda **İlerleme Kaydı** bölümünü güncelle.

## 1. Ürün vizyonu

Schat; kullanıcıların kalıcı sosyal profillere, kişi listelerine veya varsayılan sohbet geçmişine ihtiyaç duymadan geçici odalarda iletişim kurabildiği, gizlilik odaklı, ücretsiz ve açık kaynaklı bir masaüstü mesajlaşma uygulamasıdır.

Temel ilke: **Önce çalışan, sonra güvenilir, sonra anlaşılır, en sonunda büyüyen bir ürün.**

## 2. Kesinleşen ürün kararları

| Alan | Karar |
|---|---|
| Platform | Masaüstü: öncelik Windows; ardından Linux ve macOS |
| Arayüz teknolojisi | Python + PySide6 |
| Kimlik | İsteğe bağlı; temel kullanımda çevrimiçi hesap zorunlu değil |
| Ağ mimarisi | Hibrit: P2P mümkün olduğunda doğrudan bağlantı, gerektiğinde relay |
| Lisans/gelir yaklaşımı | Ücretsiz ve açık kaynak; temel iletişim/güvenlik özellikleri ücret duvarı arkasına alınmayacak |
| Görsel kimlik | Modern koyu arayüz, mor/violet vurgu, sade ve premium görünüm; açık tema da desteklenecek |
| Ürün odağı | Sosyal ağ değil, geçici oturum ve oda temelli özel iletişim |
| Kalıcı kişiler/sohbet arşivi | Varsayılan üründe bulunmayacak |

## 3. Gizlilik odaklı navigasyon ve kullanım modeli

### Sol navigasyonda bulunacaklar

1. **Aktif oturumlar** — yalnızca şu anda katılınmış odalar/oturumlar.
2. **Yeni oda oluştur** — yeni bir iletişim odası başlatma.
3. **Odaya katıl** — oda kodu ile mevcut odaya girme.
4. **Güvenlik durumu** — şifreleme ve doğrulama durumunu anlaşılır şekilde gösterme.
5. **Bağlantı durumu** — P2P/relay bağlantı türü ve bağlantı sağlığı.
6. **Ayarlar** — tema, bildirim, gizlilik ve bağlantı tercihleri.
7. **Hakkında** — sürüm, lisans ve proje bilgileri.

### Özellikle eklenmeyecekler

- Kalıcı kişiler/rehber sekmesi.
- Kaydedilen mesajlar veya favoriler.
- Son görüşmeler / kalıcı sohbet geçmişi listesi.
- Takip sistemi, sosyal profil akışı veya çevrimiçi arkadaş listesi.
- Kullanıcıyı kalıcı sohbet arşivi oluşturmaya yönlendiren varsayılan özellikler.

### Oturum ve veri davranışı

- Mesajlar varsayılan olarak RAM'de tutulur.
- Uygulama/oda kapatıldığında geçici oturum verileri temizlenir.
- Kullanıcı açıkça etkinleştirmedikçe mesajlar diske yazılmaz.
- İleride isteğe bağlı dışa aktarma gerekirse bunun gizlilik etkisi açıkça anlatılır ve varsayılan kapalı gelir.
- Aktif oturum görünümü yalnızca mevcut uygulama oturumunun durumunu gösterir; geçmiş görüşme arşivi değildir.

**Gizlilik notu:** RAM'de tutma tek başına tam silinme veya tam gizlilik garantisi değildir. Takas alanı, çökme dökümleri, günlükler, işletim sistemi önbellekleri, ekran görüntüleri ve uç nokta güvenliği ayrıca değerlendirilmelidir. Kullanıcıya doğrulanmamış “iz bırakmaz” veya “tamamen anonim” iddiaları sunulmayacak.

## 4. Mevcut kaynak kodu hakkında başlangıç bilgisi

İncelenen ZIP arşivindeki README ve kaynak yapısına göre proje şu bileşenleri içeriyor:

- Mevcut arayüz: Tkinter.
- Şifreleme yapı taşları: X25519, HKDF-SHA256, AES-256-GCM; Ed25519 imza ve SAS doğrulama akışı.
- Sinyalleşme/relay: TLS üzerinden MQTT.
- Ağ: STUN/UDP tabanlı P2P altyapısı.
- Oda ve mesaj protokolü: `room.py`, `messages.py` ve ilişkili modüller.
- Depolama: varsayılan RAM yaklaşımı ve isteğe bağlı dosya kaydı.
- Medya: JPEG/PNG/GIF görsel paylaşımı.
- Testler ve paketleme betikleri mevcut.

Bu liste kaynak kodu/README incelemesinden gelen başlangıç envanteridir; güvenlik denetimi veya tüm işlevlerin gerçek ortamda çalıştığının kanıtı değildir. README'de P2P katmanının mevcut olmasına rağmen güncel iletişimin relay üzerinden yürüyebildiğine ilişkin sınırlama belirtilmiştir. Gerçek P2P davranışı test edilmelidir.

### Geçiş ilkesi

- PySide6 arayüzü ayrı bir `desktop/` paketi altında geliştirilecek.
- İletişim, şifreleme ve oda mantığı mümkün olduğunca UI'dan bağımsız tutulacak.
- Tkinter'a bağlı kodlar yeni arayüze taşınmayacak. Geçiş tamamlanana kadar eski kod kaynak kontrolünde geri dönüş noktası olarak tutulacak; yeni masaüstü giriş noktası PySide6 olacak.
- Mevcut çalışan özellikler test edilmeden silinmeyecek veya yeniden yazılmayacak.

## 5. Önerilen hedef klasör yapısı

```text
Schat/
├── main.py                    # PySide6 giriş noktası
├── requirements.txt
├── plan.md
├── secretchat/                # UI'dan bağımsız çekirdek mümkün olduğunca burada
│   ├── crypto.py
│   ├── messages.py
│   ├── signaling.py
│   ├── p2p.py
│   ├── room.py
│   ├── storage.py
│   └── ...
├── desktop/
│   ├── main.py                # Yeni PySide6 giriş noktası
│   ├── app.py
│   ├── windows/
│   │   ├── main_window.py
│   │   ├── settings_window.py
│   │   └── verification_window.py
│   ├── views/
│   │   ├── welcome_view.py
│   │   ├── active_sessions_view.py
│   │   ├── create_room_view.py
│   │   ├── join_room_view.py
│   │   └── chat_view.py
│   ├── components/
│   │   ├── sidebar.py
│   │   ├── session_item.py
│   │   ├── chat_bubble.py
│   │   └── message_input.py
│   ├── styles/
│   │   ├── dark.qss
│   │   └── light.qss
│   └── resources/
└── tests/
```

Klasörler mevcut kodla karşılaştırılarak kademeli oluşturulacak; sırf bu şemaya uymak için çalışan modüller gereksiz yere taşınmayacak.

## 6. Yol haritası ve adım adım görevler

### Aşama 0 — Projeyi güvenli geliştirme ortamına alma

- [ ] ZIP'i ayrı bir çalışma klasörüne çıkar.
- [ ] Git deposunda yeni bir dal aç: `feature/pyside6-desktop`.
- [ ] Python sürümünü ve mevcut bağımlılıkları kaydet.
- [ ] Sanal ortam oluştur ve bağımlılıkları kur.
- [ ] Mevcut testleri çalıştır; başlangıç sonuçlarını kaydet.
- [ ] Testlerin çalışmamasına neden olan eksik bağımlılıkları ve ortam sorunlarını kod hatalarından ayır.
- [ ] Mevcut uygulamanın temel akışlarını elle doğrula: oda oluşturma, odaya katılma, mesajlaşma, SAS ve görsel paylaşımı.

**Tamamlanma ölçütü:** Başlangıç test sonucu ve mevcut davranış envanteri yazılı; geri dönüş için temiz Git noktası mevcut.

### Aşama 1 — Çekirdek ile arayüz arasındaki sınırı belirleme

- [ ] `ui.py`, `components.py`, `theme.py`, `emoji_picker.py` gibi arayüz bağımlı modülleri incele.
- [ ] `room.py`, `crypto.py`, `messages.py`, `signaling.py`, `p2p.py`, `storage.py` bağımlılıklarını haritala.
- [ ] Çekirdeğin Tkinter import etmediğini doğrula; varsa UI bağımlılığını adaptör/arayüz katmanına taşı.
- [ ] UI'nın çağıracağı dar bir uygulama servisi/API tasarla: oda oluştur, odaya katıl, mesaj gönder, ayrıl, durum al.
- [ ] Ağ olaylarını PySide6 ana iş parçacığını kilitlemeden iletmek için Qt signals/slots veya uygun worker yapısı tasarla.
- [ ] Şifreleme/anahtar işlemlerini UI koduna taşımamaya dikkat et.

**Tamamlanma ölçütü:** PySide6 ekranları çekirdek modülleri doğrudan yönetmek yerine tanımlı servis katmanını kullanıyor.

### Aşama 2 — PySide6 temel uygulaması ve tasarım sistemi

- [ ] PySide6'yı sanal ortama kur ve sürümünü sabitle.
- [ ] `desktop/main.py` giriş noktasını oluştur.
- [ ] Ana pencere boyutları, minimum boyut, pencere davranışı ve ölçeklenebilir yerleşimi ayarla.
- [ ] Renk değişkenleri, yazı tipleri, boşluklar, köşe yuvarlaklıkları ve buton stillerini belirle.
- [ ] Koyu temayı varsayılan; açık temayı desteklenen alternatif olarak oluştur.
- [ ] Klavye erişilebilirliği, odak göstergeleri ve okunabilir kontrastı kontrol et.
- [ ] Pencere yeniden boyutlandırıldığında yerleşimin bozulmadığını test et.

**Tasarım yönü:** Koyu antrasit zemin, mor/violet vurgu, sade kartlar, yuvarlatılmış köşeler ve gereksiz dekorasyondan kaçınan modern masaüstü görünümü.

### Aşama 3 — Gizlilik odaklı ana navigasyon ve ekranlar

- [ ] Sol navigasyona yalnızca: Aktif oturumlar, Yeni oda oluştur, Odaya katıl, Güvenlik durumu, Bağlantı durumu, Ayarlar, Hakkında ekle.
- [ ] Kişiler, kaydedilen mesajlar, son görüşmeler ve kalıcı sohbet arşivi bölümlerini tasarıma ekleme.
- [ ] İlk açılış/karşılama ekranı oluştur.
- [ ] Oda oluşturma ekranını oluştur.
- [ ] Oda koduyla katılma ekranını oluştur.
- [ ] Aktif oturumlar görünümünü oluştur; yalnızca mevcut oturumları göster.
- [ ] Sohbet görünümünü ve mesaj yazma alanını oluştur.
- [ ] SAS doğrulama penceresini oluştur.
- [ ] Güvenlik ve bağlantı durumlarını renk dışında metin/ikonla da anlat.
- [ ] Ayarlar ekranında tema, bildirim ve gizlilik seçeneklerini grupla.

**Tamamlanma ölçütü:** Ekranlar gerçek ağ bağlantısı olmadan örnek verilerle gezilebilir ve navigasyon kararıyla tutarlıdır.

### Aşama 4 — Mesajlaşma çekirdeği entegrasyonu

- [ ] Oda oluşturma servisini PySide6 arayüzüne bağla.
- [ ] Odaya katılma servisini bağla.
- [ ] Gelen mesajları güvenli biçimde UI'ya ilet.
- [ ] Giden mesajları çekirdek üzerinden gönder.
- [ ] Ağ işlemlerinin UI'ı dondurmadığını doğrula.
- [ ] Bağlanıyor/bağlandı/yeniden bağlanıyor/bağlantı kesildi durumlarını ekle.
- [ ] P2P veya relay yolunu doğru kaynaktan gelen durum bilgisiyle göster.
- [ ] Yinelenen mesaj, yeniden bağlanma ve oda üyeliği değişimlerini test et.
- [ ] SAS doğrulaması tamamlanmadan güvenli oturum kuruldu izlenimi verme.
- [ ] Görsel/dosya paylaşımını mevcut medya ve şifreleme akışıyla entegre et.

**Tamamlanma ölçütü:** İki ayrı uygulama örneği arasında uçtan uca temel sohbet akışı çalışıyor ve UI yanıt verebilir kalıyor.

### Aşama 5 — Gizlilik, güvenlik ve veri minimizasyonu

- [ ] Mesajların varsayılan olarak diske yazılmadığını doğrula.
- [ ] Uygulama/oda kapanışında geçici bellek verilerini mümkün olduğunca temizle.
- [ ] Loglarda mesaj gövdesi, anahtar, oda sırrı veya hassas içerik bulunmadığını denetle.
- [ ] Hata raporları ve crash loglarının hassas veri sızdırmadığını kontrol et.
- [ ] Oda kodu, takma ad, zamanlama ve paket boyutu gibi metadata görünürlüğünü belgele.
- [ ] Anahtar yaşam döngüsü, replay koruması, grup anahtarı rotasyonu ve ileri gizlilik konularını teknik incelemeye al.
- [ ] Bağımsız güvenlik incelemesi yapılmadan “tam anonim”, “iz bırakmaz” veya “Signal seviyesinde güvenli” gibi iddialar kullanma.
- [ ] İsteğe bağlı dosyaya kaydetme varsa varsayılan kapalı tut ve açık onay iste.

**Tamamlanma ölçütü:** Tehdit modeli, veri akışı ve bilinen sınırlamalar dokümante edilmiş; kritik güvenlik testleri tanımlanmış.

### Aşama 6 — Kalite, kullanılabilirlik ve erişilebilirlik

- [ ] Hatalı oda kodu, erişilemeyen broker, bağlantı kesilmesi ve dosya hataları için anlaşılır hata mesajları ekle.
- [ ] Klavye ile temel kullanım ve odak sırasını test et.
- [ ] Yüksek DPI ve farklı ekran boyutlarını test et.
- [ ] Koyu/açık tema kontrastını kontrol et.
- [ ] Mesaj uzunluğu, emoji, Türkçe karakter ve dosya boyutu sınırlarını test et.
- [ ] Uygulama kapanışı ve yeniden başlatma davranışını test et.
- [ ] Birden fazla eşzamanlı oda ve kullanıcı senaryolarını test et.

### Aşama 7 — Masaüstü paketleme ve yayın

- [ ] Windows için PyInstaller paketini oluştur.
- [ ] Linux paketleme/çalıştırma sürecini doğrula.
- [ ] macOS derleme ve imzalama gereksinimlerini ayrı doğrula.
- [ ] Sürüm numarası ve değişiklik günlüğü oluştur.
- [ ] GitHub Releases üzerinden test sürümü yayınla.
- [ ] Kurulum, güncelleme ve kaldırma yönergelerini yaz.
- [ ] Kullanıcıdan hata raporu alırken hassas veri toplamayan şablon hazırla.

## 7. MVP kapsamı

### MVP'de bulunacak

- Masaüstü uygulaması (ilk hedef Windows).
- PySide6 modern arayüz.
- Oda oluşturma ve oda koduyla katılma.
- Bire bir ve grup sohbeti (mevcut çekirdeğin doğrulanmış destek kapsamına göre).
- Takma adın isteğe bağlı kullanımı/otomatik takma ad.
- E2EE ve SAS doğrulama akışı (testleri geçmesi şartıyla).
- P2P denemesi ve relay fallback; gerçek bağlantı yolu kullanıcıya doğru gösterilmeli.
- Yeniden bağlanma ve bağlantı durumu.
- RAM varsayılanlı geçici mesajlar.
- Temel görsel paylaşımı.
- Koyu ve açık tema.
- Güvenlik ve bağlantı durumu ekranları.

### MVP dışında tutulacak

- Kişi rehberi ve kalıcı arkadaş listesi.
- Kaydedilen mesajlar/favoriler.
- Kalıcı sohbet geçmişi ve bulut senkronizasyonu.
- Sosyal akış, takip sistemi ve profil keşfi.
- Sesli/görüntülü arama.
- Mobil ve web istemcileri.
- Abonelik/paywall ile temel güvenlik özelliklerini kısıtlama.

## 8. Test ve başarı ölçütleri

Bunlar başlangıç hedefleridir; mevcut performans ölçümü değildir.

- Temel oda oluşturma/katılma akışlarının tekrarlanabilir biçimde çalışması.
- Mesaj kaybı, yinelenen mesaj ve reconnect senaryolarının otomatik test edilmesi.
- Şifreleme ve SAS akışlarının pozitif/negatif testleri.
- UI'nın ağ işlemi sırasında donmaması.
- Loglarda hassas içerik bulunmaması.
- Yayın öncesi kritik/ağır güvenlik hatası bulunmaması.
- İlk dış test grubundan kullanılabilirlik ve hata geri bildirimi alınması.

## 9. Geliştirme çalışma kuralları

1. Bir seferde tek aşamaya odaklan.
2. Her değişiklikten önce ilgili testleri çalıştır.
3. Çalışan çekirdek kodunu gerekmedikçe yeniden yazma.
4. Her önemli değişiklikte küçük Git commit'i oluştur.
5. Güvenlik iddialarını test veya denetim kanıtı olmadan büyütme.
6. UI metinlerinde bağlantı ve şifreleme durumunu olduğundan iyi gösterme.
7. Proje yarıda kalırsa aşağıdaki oturum kaydını güncelle.

## 10. İlerleme kaydı

### Son tamamlanan aşama

- Ürün yönü, PySide6 geçişi ve gizlilik odaklı navigasyon kararları netleştirildi; ayrıntılı aktarım özeti `docs/chat-handoff.md` dosyasında.
- Python 3.12.10 proje içine `.tools/python312` altında kuruldu; `.venv` oluşturuldu ve runtime/geliştirme paketleri yüklendi.
- `feature/pyside6-desktop` dalı ve `3036f1a` başlangıç commit'i oluşturuldu.
- `desktop/` altında PySide6 uygulaması oluşturuldu; oda oluşturma/katılma, SAS, metin/fotoğraf, düzenleme/silme, katılımcı ve açık/koyu tema akışları bağlandı.
- Kök `main.py` PySide6 uygulamasını başlatıyor; Tkinter UI modülleri ve onlara bağlı eski arayüz testleri kaldırıldı.
- Oda katmanına katılımcı listesi callback'i eklendi; tuzak oda kodları bağlantı başlamadan loglanıp reddediliyor.
- Eski arayüzün kullanılmayan görsel önizlemeleri ve tema ekran görüntüsü araçları kaldırıldı.

### Şu anki durum

- [x] Schat kaynak ZIP'i incelendi.
- [x] PySide6 masaüstü arayüzü tercih edildi.
- [x] Gizlilik odaklı, oturum temelli navigasyon kararı alındı.
- [x] Son iki Schat sohbetindeki kararlar `docs/chat-handoff.md` içine aktarıldı.
- [x] UI ile çekirdek arasındaki mevcut Tkinter import sınırı tarandı.
- [x] Python 3.12 tabanlı geliştirme ortamı ve PySide6 hazırlandı.
- [x] Çekirdek ve PySide6 servis testleri başarıyla çalıştırıldı; çevrimdışı çalıştırmada ağ testleri atlandı.
- [x] Çekirdek/UI sınırı için Qt sinyalli oda uygulama servisi oluşturuldu.
- [x] PySide6 navigasyon, oda oluşturma/katılma, SAS doğrulama, metin/fotoğraf ve mesaj düzenleme/silme akışları bağlandı.
- [x] Katılımcı listesi ve MQTT/TLS relay durumu gösteriliyor; P2P'nin etkin olmadığı açıkça belirtiliyor.
- [x] Boş takma ad için otomatik rumuz ve geçersiz rumuz geri bildirimi eklendi.
- [x] Açık/koyu tema seçimi cihazda saklanıyor.
- [x] Kullanılmayan Tkinter UI modülleri ve yalnızca onlara ait test/araçlar temizlendi.

### Bu oturumdaki test/ortam bulguları

- Python 3.12.10 `.tools/python312` altına kuruldu; `.venv` Python 3.12 ile oluşturuldu.
- PySide6 Essentials 6.12.1 ve kilitli runtime/dev paketleri kuruldu; `pip check` temiz.
- Pencere başlatma kontrolünde 7 sayfa ve Qt sinyalli `SessionController` oluşturuldu.
- Oda açma/katılma ve SAS onayları arka plan iş parçacıklarından yönetiliyor; sohbet kapanışında oda durdurulup geçici oturum görünümü temizleniyor.
- Fotoğraf önizlemesi, kendi mesajını düzenleme/silme ve katılımcı callback'i yeni arayüzde mevcut.
- Açık/koyu QSS temaları eklendi; Windows paketleme komutu iki tema dosyasını da exe'ye dahil ediyor.
- Eski Tkinter UI dosyaları, font/tema/yerleşim testleri ve Tkinter-only görsel dönüştürücü kaldırıldı; çekirdek, protokol, kripto, depolama ve honeypot testleri korundu.
- Kök `main.py` yeni PySide6 giriş noktası oldu.
- Hata ayıklama smoke kontrolünde metin/fotoğraf satırları, düzenleme/silme sinyalleri ve katılımcı etiketi görüntülendi; `pip check` temiz.
- PyInstaller 6.22.3 ile `dist/Schat.exe` oluşturuldu (49.2 MB); arşiv listesinde `desktop/styles/dark.qss` ve `light.qss` ikisi de bulundu.
- Gerçek MQTT/TLS bağlantısında Host ve Client SAS değerleri eşleşti; iki yönde test mesajları iletildi.
- Host'un kendi sistem mesajı relay yankısı üye olmayan gönderici gibi loglanıyordu; `secretchat/room.py` içinde bu yankı güvenli biçimde yok sayılacak şekilde düzeltildi ve canlı kontrol tekrar temiz geçti.
- Düzeltmeden sonra Windows exe yeniden oluşturuldu (49,220,262 bayt); arşivde koyu ve açık tema QSS dosyaları doğrulandı.
- `tests/test_session_controller.py` eklendi: oda oluşturma/mesaj gönderme, tuzak oda kodunu bağlantıdan önce reddetme ve oturum kapanış temizliği kapsanıyor.
- `SKIP_NET=1 .venv\\Scripts\\python.exe -m pytest -q` sonucu: 49 geçti, 2 ağ testi atlandı. PySide6 servis testleri tek başına da 3/3 geçti.
- Çevrim içi testler dahil tam paket `pytest -q` ile 51 geçti (34,63 sn).
- `build_exe.bat` sabitlenmiş bağımlılıklarla başarıyla çalıştı; son `dist/Schat.exe` 49,219,705 bayt. Arşivde iki QSS tema dosyası bulundu.
- Son exe Explorer'dan açıldı. Kullanıcı oda kurma/katılma ekranında sorun olmadığını doğruladı.
- `dist/Schat.exe.sha256` yan dosyası oluşturuldu; `dist/Schat-Windows.zip` içine exe ve checksum eklendi, ZIP içeriği ve SHA-256 eşleşmesi doğrulandı.
- İlk dış test grubu için Windows beta kontrol listesi `docs/beta-smoke-test.md` içinde hazırlandı.
- Windows geliştirme derlemesi ve teslim bilgileri `docs/windows-release.md` içine yazıldı; README bu nota yönlendiriyor ve var olmayan CI iddiası kaldırıldı.
- `dist/Schat.exe` Windows Dosya Gezgini'nden çift tıklanınca açıldı ve ana ekran göründü. Konsollu tanılama derlemesinde gezinme ve tema düğmesi de çalıştı.
- Geçişte kullanılmayan `_repro_chat` görüntüleri/scripti, eski tema önizlemeleri, `THEME.md`, `docs/theme_*.png`, `tools/shot_theme.py` ve `tools/smoke_theme.py` kaldırıldı.
- Tkinter importları ve Tkinter'a özgü fotoğraf dönüştürücü yeni uygulamadan kaldırıldı.

### Sıradaki somut adım

1. İlk dış test grubundan beta kontrol listesine göre geri bildirim al; tekrar eden bulguları düzeltme sırasına koy.

### Oturum sonu kaydı şablonu

Her çalışma oturumundan sonra doldur:

- **Tarih:**
- **Tamamlanan işler:**
- **Değiştirilen dosyalar:**
- **Çalıştırılan testler ve sonuçları:**
- **Bilinen hatalar/engeller:**
- **Son Git commit:**
- **Bir sonraki tek somut adım:**

## 11. Yeni sohbette devam etme talimatı

Bu projeye devam ederken önce `plan.md` dosyasını oku. Tamamlanmış işleri tekrar yapma. “İlerleme kaydı” ve “Sıradaki somut adım” bölümlerini esas al. Önce ilgili dosyaları incele, ardından küçük ve test edilebilir değişiklikler yap. Mevcut şifreleme ve iletişim çekirdeğini koru; PySide6 arayüzünü ayrı katmanda geliştir. Gizlilik kararlarına aykırı kişi listesi, kayıtlı mesaj veya varsayılan kalıcı sohbet geçmişi ekleme. Her oturum sonunda plan dosyasını güncelle.
