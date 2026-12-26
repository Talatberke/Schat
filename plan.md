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

- [x] ZIP'i ayrı bir çalışma klasörüne çıkar.
- [x] Git deposunda yeni bir dal aç: `feature/pyside6-desktop`.
- [x] Python sürümünü ve mevcut bağımlılıkları kaydet.
- [x] Sanal ortam oluştur ve bağımlılıkları kur.
- [x] Mevcut testleri çalıştır; başlangıç sonuçlarını kaydet.
- [x] Testlerin çalışmamasına neden olan eksik bağımlılıkları ve ortam sorunlarını kod hatalarından ayır.
- [ ] Mevcut uygulamanın temel akışlarını elle doğrula: oda oluşturma, odaya katılma, mesajlaşma, SAS ve görsel paylaşımı.

**Tamamlanma ölçütü:** Başlangıç test sonucu ve mevcut davranış envanteri yazılı; geri dönüş için temiz Git noktası mevcut.

### Aşama 1 — Çekirdek ile arayüz arasındaki sınırı belirleme

- [x] `ui.py`, `components.py`, `theme.py`, `emoji_picker.py` gibi arayüz bağımlı modülleri incele.
- [x] `room.py`, `crypto.py`, `messages.py`, `signaling.py`, `p2p.py`, `storage.py` bağımlılıklarını haritala.
- [x] Çekirdeğin Tkinter import etmediğini doğrula; varsa UI bağımlılığını adaptör/arayüz katmanına taşı.
- [x] UI'nın çağıracağı dar bir uygulama servisi/API tasarla: oda oluştur, odaya katıl, mesaj gönder, ayrıl, durum al.
- [x] Ağ olaylarını PySide6 ana iş parçacığını kilitlemeden iletmek için Qt signals/slots veya uygun worker yapısı tasarla.
- [x] Şifreleme/anahtar işlemlerini UI koduna taşımamaya dikkat et.

**Tamamlanma ölçütü:** PySide6 ekranları çekirdek modülleri doğrudan yönetmek yerine tanımlı servis katmanını kullanıyor.

### Aşama 2 — PySide6 temel uygulaması ve tasarım sistemi

- [x] PySide6'yı sanal ortama kur ve sürümünü sabitle.
- [x] `desktop/main.py` giriş noktasını oluştur.
- [x] Ana pencere boyutları, minimum boyut, pencere davranışı ve ölçeklenebilir yerleşimi ayarla.
- [x] Renk değişkenleri, yazı tipleri, boşluklar, köşe yuvarlaklıkları ve buton stillerini belirle.
- [x] Koyu temayı varsayılan; açık temayı desteklenen alternatif olarak oluştur.
- [x] Klavye erişilebilirliği, odak göstergeleri ve okunabilir kontrastı kontrol et.
- [x] Pencere yeniden boyutlandırıldığında yerleşimin bozulmadığını test et.

**Tasarım yönü:** Koyu antrasit zemin, mor/violet vurgu, sade kartlar, yuvarlatılmış köşeler ve gereksiz dekorasyondan kaçınan modern masaüstü görünümü.

### Aşama 3 — Gizlilik odaklı ana navigasyon ve ekranlar

- [x] Sol navigasyona yalnızca: Aktif oturumlar, Yeni oda oluştur, Odaya katıl, Güvenlik durumu, Bağlantı durumu, Ayarlar, Hakkında ekle.
- [x] Kişiler, kaydedilen mesajlar, son görüşmeler ve kalıcı sohbet arşivi bölümlerini tasarıma ekleme.
- [x] İlk açılış/karşılama ekranı oluştur (`desktop/windows/welcome_dialog.py`; ayarlardan yeniden açılabilir).
- [x] Oda oluşturma ekranını oluştur.
- [x] Oda koduyla katılma ekranını oluştur.
- [x] Aktif oturumlar görünümünü oluştur; yalnızca mevcut oturumları göster.
- [x] Sohbet görünümünü ve mesaj yazma alanını oluştur.
- [x] SAS doğrulama penceresini oluştur.
- [x] Güvenlik ve bağlantı durumlarını renk dışında metin/ikonla da anlat.
- [x] Ayarlar ekranında tema, bildirim ve gizlilik seçeneklerini grupla (üç `QGroupBox`; bildirim aç/kapa ve içerik gizleme kalıcı, gerçek davranışa bağlı).

**Tamamlanma ölçütü:** Ekranlar gerçek ağ bağlantısı olmadan örnek verilerle gezilebilir ve navigasyon kararıyla tutarlıdır.

### Aşama 4 — Mesajlaşma çekirdeği entegrasyonu

- [x] Oda oluşturma servisini PySide6 arayüzüne bağla.
- [x] Odaya katılma servisini bağla.
- [x] Gelen mesajları güvenli biçimde UI'ya ilet.
- [x] Giden mesajları çekirdek üzerinden gönder.
- [x] Ağ işlemlerinin UI'ı dondurmadığını doğrula.
- [x] Bağlanıyor/bağlandı/yeniden bağlanıyor/bağlantı kesildi durumlarını ekle (`SignalingChannel` durum makinesi + üstel geri çekilmeyle yeniden bağlanma).
- [x] P2P veya relay yolunu doğru kaynaktan gelen durum bilgisiyle göster (`room.transport` → `SessionController.get_status()` → Bağlantı durumu sayfası; sabit metin kaldırıldı).
- [x] Yinelenen mesaj, yeniden bağlanma ve oda üyeliği değişimlerini test et (DATA zarfı replay tekilleştirme, UI `msg_id` yinelenmesi, bağlantı durumu ve yeniden bağlanma testleri; üyelik değişimi testleri mevcut).
- [x] SAS doğrulaması tamamlanmadan güvenli oturum kuruldu izlenimi verme.
- [x] Görsel/dosya paylaşımını mevcut medya ve şifreleme akışıyla entegre et (E2EE fotoğraf paylaşımı canlı broker'da uçtan uca doğrulandı; genel dosya türü protokolü bu sürümde bulunmuyor).

**Tamamlanma ölçütü:** İki ayrı uygulama örneği arasında uçtan uca temel sohbet akışı çalışıyor ve UI yanıt verebilir kalıyor.

### Aşama 5 — Gizlilik, güvenlik ve veri minimizasyonu

- [x] Mesajların varsayılan olarak diske yazılmadığını doğrula.
- [x] Uygulama/oda kapanışında geçici bellek verilerini mümkün olduğunca temizle.
- [x] Loglarda mesaj gövdesi, anahtar, oda sırrı veya hassas içerik bulunmadığını denetle.
- [x] Hata raporları ve crash loglarının hassas veri sızdırmadığını kontrol et; ham istisna metinlerini arayüzden kaldır.
- [x] Oda kodu, takma ad, zamanlama ve paket boyutu gibi metadata görünürlüğünü belgele.
- [x] Anahtar yaşam döngüsü, replay koruması ve grup anahtarı rotasyonunu incele; ileri gizlilik sınırlamalarını belgeledim.
- [x] Bağımsız güvenlik incelemesi yapılmadan “tam anonim”, “iz bırakmaz” veya “Signal seviyesinde güvenli” gibi iddialar kullanma (kod ve doküman taraması temiz: 0 eşleşme).
- [x] İsteğe bağlı dosyaya kaydetme varsa varsayılan kapalı tut ve açık onay iste (`ChatStore.file_path = None` varsayılan RAM modu; PySide6 arayüzünde diske kayıt etkin değil).

**Tamamlanma ölçütü:** Tehdit modeli, veri akışı ve bilinen sınırlamalar dokümante edilmiş; kritik güvenlik testleri tanımlanmış.

### Aşama 6 — Kalite, kullanılabilirlik ve erişilebilirlik

- [x] Hatalı oda kodu, erişilemeyen broker, bağlantı kesilmesi ve dosya hataları için anlaşılır hata mesajları ekle (otomatik doğrulandı: hatalı kod, bozuk görsel ve 8 MB üstü dosya yolsuz hata verir).
- [x] Temel klavye gezinmesini kontrol et: katılma formunda Tab sırası oda kodu → takma ad → katıl düğmesi; odak sınırı görünüyor.
- [x] Form etiketleri ve erişilebilir adlar uygulandı; Windows erişilebilirlik ağacında oda kodu, rumuz ve gezinme adları okundu.
- [x] Yüksek DPI ve farklı ekran boyutlarını test et (`820×560`, `1180×760`, `1920×1080` boyutlarında koyu/açık tema sidebar taşma testi geçti; gerçek Windows %125/%150 DPI gözle kontrolü beta listesinde).
- [x] Koyu/açık tema kontrastını kontrol et: koyu tema 16/16 WCAG AA geçti; açık temada `eyebrow` (`#746B7E`, 4.33:1) `#635B6C` olarak koyulaştırıldı.
- [x] Mesaj uzunluğu, emoji, Türkçe karakter ve dosya boyutu sınırlarını test et (4000 karakter sınırı, Türkçe/emoji gönderim ve 8 MB üstü görsel reddi otomatik testlerle geçti).
- [x] Uygulama kapanışı ve yeniden başlatma davranışını test et (oturum kapanışında geçici UI state temizliği ve tema kalıcılığı doğrulandı).
- [x] Boş oturumla kapatıp yeniden açınca seçili açık tema tercihi korundu.
- [x] Birden fazla eşzamanlı oda ve kullanıcı senaryolarını test et (aynı anda ikinci oda açma engeli ve tek oturum kuralı otomatik doğrulandı; canlı çok katılımcılı test beta listesinde).
- [x] Mesaj yazma alanında çekirdeğin 4000 karakter sınırını uygula; bozuk/uygunsuz görsel hatalarını kullanıcıya dosya yolu veya ham istisna göstermeden açıklanabilir duruma getir.
- [x] Kaynak incelemesi: mesaj metni sanitize edilip sınırlanıyor; görsel giriş 8 MB, boyut 1024 px ve base64 220 kB ile sınırlı; oturum denetleyicisi aynı anda tek oda nesnesi tutuyor ve kapanışta oturumu temizliyor. Bunların çalışma zamanı davranışı beta listesinde hâlâ doğrulanmalı.
- [x] Kullanıcının dar pencere ekran görüntüsündeki görsel yerleşim sorunları ve yatay arka plan şeritleri düzeltildi: `QWidget` genel `background` kuralı kaldırılıp `QLabel` şeffaf yapıldı; logo/sidebar boyutları kompaktlaştırılarak `820×560` ve `1180×760` boyutlarında taşma giderildi (`overflow: +225px → -1px` ve `+25px → -201px`); boş oturum kartına `addStretch(1)` eklendi.

### Aşama 7 — Masaüstü paketleme ve yayın

- [x] Windows için PyInstaller paketini oluştur (`dist/Schat.exe`, `dist/Schat-Windows.zip`, `dist/Schat.exe.sha256`; `build_exe.bat` üçünü otomatik üretip checksum'ı doğruluyor).
- [ ] Linux paketleme/çalıştırma sürecini doğrula (`build_exe.sh` çalıştırılabilir, `desktop/assets`, SHA-256 yan dosyası ve `PYTHON` geçersiz kılma içeriyor; gerçek Linux ortamı gerekiyor: `required: <Linux host>`).
- [ ] macOS derleme ve imzalama gereksinimlerini ayrı doğrula (`schat.icns`, macOS `.app` derlemesi ve `release.yml` hazır; Apple Developer imza kimliği ve gerçek macOS ortamı gerekiyor: `required: <macOS host + signing identity>`).
- [x] Sürüm numarası ve değişiklik günlüğü oluştur (`CHANGELOG.md`, `0.1.0-beta.1`).
- [x] GitHub Releases üzerinden test sürümü yayınla (`v0.1.0-beta.1`, `https://github.com/Talatberke/Schat/releases/tag/v0.1.0-beta.1`; `Schat.exe`, `Schat.exe.sha256` ve `Schat-Windows.zip` yüklendi).
- [x] Kurulum, güncelleme ve kaldırma yönergelerini yaz (`docs/install-guide.md`).
- [x] Kullanıcıdan hata raporu alırken hassas veri toplamayan şablon hazırla (`.github/ISSUE_TEMPLATE/bug_report.yml`).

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

1. `dist/Schat.exe` beta derlemesini gerçek Windows masaüstünde (ve %125/%150 DPI ölçeğinde) açıp ilk karşılama, ayarlar grupları, SAS onayı ve fotoğraf önizlemesini gözle doğrula; ardından `docs/beta-smoke-test.md` listesindeki canlı çok katılımcı/aktif oturum kapatma adımlarını çalıştır.

### 2026-12-25 — Aşama 6 UI/kontrast düzeltmesi ve sınır testleri

- **Tarih:** 2026-12-25
- **Tamamlanan işler:**
  - `desktop/styles/dark.qss` ve `desktop/styles/light.qss`: `QWidget` global `background` kuralı kaldırıldı, `QMainWindow`/`QDialog`/`QMessageBox`/`QInputDialog`/`QFileDialog` için arka plan tanımlandı, `QLabel { background: transparent; }` eklendi; böylece etiketlerdeki ve `contentCard` içindeki yatay arka plan şeritleri giderildi.
  - Açık temada `#eyebrow` kontrastı `#746B7E` (4.33:1) → `#635B6C` olarak yükseltildi (koyu temada ölçülen 16/16 çift WCAG AA geçti).
  - `desktop/windows/main_window.py`: sidebar genişliği `248 → 232`, `brandLogo` yüksekliği `202 → 102` (ölçek `118×96`), nav buton padding'i `12×13 → 8×12` ve divider/margin boşlukları dengelenerek `sidebar_hint` `763 → 537` px'e indirildi (`820×560` dar pencerede `overflow: +225 → -1`, `1180×760` normal pencerede `+25 → -201`).
  - `sessions` sayfasında `contentCard` dikeyde `stretch=1` aldı; boş oturum görünümüne `addStretch(1)` eklenerek aşırı dikey aralıklar kaldırıldı; aktif oda yan paneli `218 → 188` px yapıldı.
  - `tests/test_session_controller.py`: aynı anda ikinci oda açma engeli, Türkçe/emoji mesaj gönderimi ve bozuk görsel hatasında dosya yolu sızdırmama testleri eklendi.
- **Değiştirilen dosyalar:** `desktop/styles/dark.qss`, `desktop/styles/light.qss`, `desktop/windows/main_window.py`, `tests/test_session_controller.py`, `plan.md`
- **Çalıştırılan testler ve sonuçları:**
  - Çevrimdışı: `SKIP_NET=1 .\.venv\Scripts\python.exe -m pytest -q` → **52 geçti, 2 atlandı (0,95 sn)**.
  - Tam paket (canlı MQTT/TLS ağ testleri dahil): `.\.venv\Scripts\python.exe -m pytest -q` → **54 geçti (56,82 sn)**.
- **Dağıtım derlemesi:** PyInstaller 6.22.3 ile `dist/Schat.exe` yeniden derlendi (**50,212,007 bayt**), `dist/Schat-Windows.zip` (**49,877,288 bayt**) ve `dist/Schat.exe.sha256` yenilendi. SHA-256: `f516dd07f11b7310aa485964b4e5a2f318c8c46b7413a0bdda72140af208ee55`. Arşivde 2 QSS dosyası ve 4 marka/ikon dosyası doğrulandı; ZIP checksum eşleşmesi doğrulandı.
- **Bilinen hatalar/engeller:** Gerçek Windows DPI ölçekleme, ekran okuyucu ve canlı ağda çok katılımcı/aktif kapatma testleri henüz kullanıcı tarafından çalıştırılmadı.
- **Son Git commit:** `b7070df` (değişiklikler çalışma ağacında commit bekliyor)
- **Bir sonraki tek somut adım:** Yeni `dist/Schat.exe` derlemesini gerçek Windows penceresinde ve yüksek DPI ölçeğinde açıp görsel yerleşimi doğrulamak; ardından değişiklikleri commit'lemek ve açık kalan Aşama 6 canlı kontrollerini tamamlamak.

### 2026-12-25 — Schat görsel kimlik yenilemesi

- Kullanıcının sağladığı logo ve arayüz referansından koyu/açık marka görselleri ve Windows uygulama simgesi üretildi.
- PySide6 kenar çubuğuna marka görseli eklendi; tema değişince koyu/açık logo güncelleniyor. Aktif oda ekranı oda bilgisi/katılımcılar ve mesajlaşma panelleri olarak ayrıldı.
- Koyu ve açık QSS temaları antrasit/mor ve açık/lavanta paletiyle, daha belirgin odak, buton, kart, mesaj balonu ve kaydırma stilleriyle yenilendi.
- Uygulama penceresi ve PyInstaller için Schat simgesi bağlandı; build scripti `desktop/assets` klasörünü pakete ekliyor.
- `.venv` Python 3.12.10 ile tam test paketi: 51 geçti (34,42 sn).
- Global Python 3.14 ortamında PySide6 kurulu olmadığından ilk test denemesi toplanma aşamasında başarısız oldu; doğru proje ortamında tam test başarılı.
- Oda paneli düzeni dahil son kaynak değişikliklerinden sonra `.venv\Scripts\python.exe -m pytest -q`: 51 geçti (45,88 sn).
- Son güvenlik düzeltmeleriyle `dist/Schat.exe` yeniden derlendi (51,243,263 bayt); ZIP/checksum yenilendi. Tam paket 52 test geçti. SHA-256: `c0074d454850bfd0a65f449761890b8d51a2c12b6e121fd0ed4ef24ae4b32cb7`.
- Güncel derlemeyi CUA ile başlatma denemesi araç onayında reddedildi; yeni sürümün UI açılış kontrolü beta smoke testine eklendi. Önceki derlemenin açılış doğrulaması ve oda akışı kullanıcı tarafından onaylanmıştı.
- Kullanıcı dış kullanıcı geri bildirimi adımını atlamayı seçti; planın sıradaki işi Aşama 5 gizlilik/güvenlik denetimi olarak değiştirildi.

### 2026-12-26 — Aşama 0–4 tamamlama, bağlantı durumu ve dağıtım hazırlığı

- **Tarih:** 2026-12-26
- **Tamamlanan işler:**
  - Aşama 0–4 kalan maddeleri kod/test düzeyinde tamamlandı: ilk açılış karşılama ekranı, gruplanmış tema/bildirim/gizlilik ayarları, çekirdek kaynaklı bağlantı durumu makinesi ve yeniden bağlanma, `SessionController.get_status()` dar okuma API'si, mesaj yinelenmesi koruması ve canlı E2EE fotoğraf + SAS eşitliği testi.
  - Gerçek `schat.ico` / `schat.icns` üretildi (`tools/make_icons.py`); `build_exe.bat` artık `Schat.exe.sha256` ve `Schat-Windows.zip` üretip ZIP checksum'ını doğruluyor; `build_exe.sh` çalıştırılabilir, macOS `.icns` destekli ve SHA-256 yan dosyası üretiyor.
  - `.github/workflows/build.yml` doğru uygulama adı/varlıklarla düzeltildi; tag/manual tetiklemeli `.github/workflows/release.yml` eklendi; `pytest-timeout==2.4.0` dev bağımlılığa eklendi.
  - README, kurulum/güncelleme/kaldırma yönergesi, Windows dağıtım notları ve `CHANGELOG.md` güncel derleme ve test sayılarıyla eşitlendi.
- **Değiştirilen dosyalar:** `desktop/main.py`, `desktop/windows/main_window.py`, `desktop/windows/welcome_dialog.py`, `desktop/styles/{dark,light}.qss`, `desktop/services/session_controller.py`, `secretchat/{signaling,room}.py`, `build_exe.bat`, `build_exe.sh`, `requirements-dev.txt`, `.github/workflows/{build,release}.yml`, `tools/{make_icons,package_release}.py`, `tests/{test_protocol,test_integration,test_ui_stage6,test_ui_welcome_settings_connection}.py`, `docs/{windows-release,install-guide}.md`, `README.md`, `CHANGELOG.md`, `plan.md`.
- **Çalıştırılan testler ve sonuçları:**
  - Çevrimdışı `SKIP_NET=1 .\.venv\Scripts\python.exe -m pytest -q` → **65 geçti, 2 atlandı (3,56 sn)**.
  - Tam paket `.\.venv\Scripts\python.exe -m pytest -q` → **68 geçti (71,87 sn)**; `tests/test_integration.py` → **3 geçti (142,35 sn)**.
  - `build_exe.bat` → `dist/Schat.exe` **53,897,633 bayt**, SHA-256 `5aa174aab0df731b956c64f4fe66964b41909c71c9d10a895298c4bf681bcff7`; `dist/Schat-Windows.zip` **53,564,636 bayt** (checksum eşleşmesi ve 6/6 varlık doğrulandı).
- **Bilinen hatalar/engeller:** `required: <Linux host>` (Linux derleme/çalıştırma doğrulaması), `required: <macOS host + signing identity>` (macOS `.app`, codesign/notarization); gerçek ekran okuyucu, Windows %125/%150 DPI ve canlı çok katılımcı/aktif oturum kapatma insan kontrolleri beta listesinde açık. P2P taşıması ve genel dosya paylaşımı bu sürümde etkin değil.
- **Son Git commit:** `34adfcf` (yayınlanan `v0.1.0-beta.1` etiketi bu commit'te; yayın sonrası belge/yayın aracı düzeltmeleri takip eden commit'te).
- **GitHub Releases:** `v0.1.0-beta.1` yayınlandı (`https://github.com/Talatberke/Schat/releases/tag/v0.1.0-beta.1`), üç yapıt doğrulandı.
- **Bir sonraki tek somut adım:** `dist/Schat.exe` beta derlemesini gerçek Windows masaüstünde (%125/%150 DPI dahil) açıp karşılama, ayarlar, SAS onayı ve fotoğraf önizlemesini gözle doğrula; `docs/beta-smoke-test.md` listesindeki canlı çok katılımcı/aktif oturum kapatma adımlarını tamamla.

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
