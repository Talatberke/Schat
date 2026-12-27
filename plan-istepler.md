# Schat — Kullanıcı İstekleri Planı

> **Tarih:** 2026-12-26
> **Kaynak:** Kullanıcının uygulama içi ekran görüntüleri ve geri bildirimleri (5 istek).
> **Kapsam:** Bu dosya yalnızca bu oturumda toplanan kullanıcı isteklerini planlar. Mevcut `plan.md` (yol haritası) ve `C:\Users\Berke\Desktop\plan.md` dosyalarına dokunulmaz; bu dosya onlardan ayrıdır.
> **Uygulama sırası önerisi:** İstek 3 (hata) → İstek 5 (sohbet ekranı) → İstek 4 (ayarlar/tema/font) → İstek 2 (güvenlik günlüğü) → İstek 1 (Hakkında).

## Özet tablo

| # | Ekran / Konu | İstek | Öncelik | Durum |
|---|---|---|---|---|
| 1 | Hakkında | Boş kart; uygulamanın nasıl çalıştığına dair özet ve GitHub adresi eklensin | Düşük | Planlandı |
| 2 | Güvenlik durumu | Çok boş/gereksiz; anlamlı hale getir veya kaldır; "anlık log" sistemi | Orta | Planlandı |
| 3 | Oda oluşturma | "Oda oluştur"a basınca önce "Bağlantı kesildi" hatası görünüyor, sonra oda açılıyor | Yüksek (hata) | Planlandı |
| 4 | Ayarlar | Kutu seçim stili kötü, işaretli/işaretsiz zor ayırt ediliyor; yazı tipi boyutu ve Google Fonts entegrasyonu | Orta | Planlandı |
| 5 | Sohbet ekranı | Emoji düğmesi yok; Düzenle/Sil/Fotoğraf üst çubukta; hover/sağ tık ikonları ve fotoğraf ikonu | Yüksek | Planlandı |

---

## İstek 1 — Hakkında sayfası

### Mevcut durum
- `desktop/windows/main_window.py` → `_populate_card`, `info["about"]` yalnızca şunu içeriyor:
  - Başlık: "Schat Desktop"
  - Metin: "Hesapsız kullanım · Geçici odalar · Açık kaynak\n\nArayüz geçişi geliştirme aşamasındadır."
- Sayfanın geri kalanı boş; sürüm, bağlantı veya çalışma mantığı özeti yok.
- Depoda `LICENSE` dosyası bulunmuyor; lisans adı uydurulmamalı.

### Hedef
Hakkında sayfası; uygulamanın ne yaptığını kısa ve dürüst bir dille anlatan, GitHub adresine ve sürüme yer veren dolu bir sayfa olsun.

### İçerik taslağı
1. **Başlık:** "Schat Desktop" + sürüm rozeti (`0.1.0-beta.1`, tek bir sabitten okunur: `desktop/__init__.py` içinde `APP_VERSION`).
2. **Nasıl çalışır? (kısa özet):**
   - Hesap gerekmez; oda oluşturulur, 5 karakterli oda kodu paylaşılır, karşı taraf kodla katılır.
   - El sıkışma: X25519 + HKDF-SHA256 → AES-256-GCM; mesajlar Ed25519 imzalı zarflarla taşınır.
   - Her iki taraf 6 haneli SAS kodunu doğrulamadan oda anahtarı dağıtılmaz.
   - Taşıma: şifreli zarflar MQTT/TLS relay üzerinden gider (P2P bu sürümde etkin değil).
   - Mesajlar varsayılan olarak RAM'de tutulur; oda kapanınca görünüm temizlenir.
3. **Bağlantılar:**
   - GitHub: `https://github.com/Talatberke/Schat` — tıklanabilir, seçilebilir metin (`QLabel.setOpenExternalLinks(True)`, `setTextFormat(RichText)`).
   - Sürüm notları / Releases: `https://github.com/Talatberke/Schat/releases`.
4. **Notlar:** "Kod imzasız beta derlemesidir.", "Bağımsız güvenlik denetimi henüz yapılmadı." gibi kısa, dürüst sınırlama satırları.
5. "Arayüz geçişi geliştirme aşamasındadır." ifadesi kaldırılır veya "Beta" olarak güncellenir.
6. Lisans dosyası eklenmesi istenirse ayrı bir iş olarak `LICENSE` oluşturulur; eklenmeden belirli bir lisans adı yazılmaz.

### Değişecek dosyalar
- `desktop/windows/main_window.py` (`about` sayfası)
- `desktop/__init__.py` (`APP_VERSION`)
- `desktop/styles/dark.qss`, `desktop/styles/light.qss` (başlık, rozet, bağlantı ve info satırı stilleri)
- `tests/test_ui_welcome_settings_connection.py` veya yeni `tests/test_ui_about.py`

### Kabul kriterleri
- Hakkında sayfasında sürüm, 4–5 maddelik çalışma özeti ve tıklanabilir GitHub adresi görünür.
- Bağlantı metni erişilebilir (`setAccessibleName`, `setAccessibleDescription`) ve koyu/açık temada okunur.
- `0.1.0-beta.1` gibi sürüm bilgisi tek yerden gelir; elle iki yerde güncellenmez.
- Sayfa 820×560 dar pencerede taşma yapmaz (kaydırma gerekirse dikey `QScrollArea`).

---

## İstek 2 — Güvenlik durumu sayfası ("anlık log" sistemi)

### Mevcut durum
- `desktop/windows/main_window.py` → `_populate_card`, `info["security"]`: yalnızca başlık ve "Katılımcıların oda anahtarı almadan önce SAS kodunu doğrulaması gerekir." metni.
- Oturum yokken sayfa tamamen boş bir karttan ibaret.

### Karar
Sayfayı kaldırmak yerine **canlı oturum güvenlik özeti + anlık (RAM) güvenlik günlüğü** ile doldur. Kullanıcı bu kapsamı istemezse geri dönüş: `NAV_ITEMS` içinden "Güvenlik durumu" öğesini ve ilgili sayfayı kaldırmak. Varsayılan uygulama günlük sistemidir.

### Bölüm A — Oturum güvenlik özeti (canlı kartlar)
Yalnızca gerçek durumdan okunur, sabit/dekoratif metin yazılmaz:
- **Şifreleme:** "X25519 → HKDF-SHA256 → AES-256-GCM · Ed25519 imza" (oturum açıkken "Etkin", değilse "Oturum yok").
- **SAS doğrulaması:** "Doğrulandı" / "Bekliyor" / "Reddedildi"; doğrulanan katılımcı sayısı `x/y`.
- **Katılımcılar:** aktif katılımcı sayısı ve rol (Oda kurucusu / Katılımcı).
- **Anahtar rotasyonu:** oturumda gerçekleşen grup anahtarı yenileme sayısı.
- **Taşıma:** çekirdekten gelen `room.transport` değeri → "MQTT/TLS relay (P2P etkin değil)".

Kurucu tarafında onay bekleyen katılımcı varsa ("SAS onayı bekleniyor: rumuz") bilgisi gösterilir. Oturum yokken kartlar "Oturum yok" durumunu ve sayfanın ne işe yaradığını kısa bir açıklamayla gösterir.

### Bölüm B — Anlık güvenlik günlüğü
- **Yaşam döngüsü:** Yalnızca RAM'de, oturum başlayınca boş başlar; oturum kapanınca (`session_stopped`) ve uygulama kapanınca (`shutdown`) tamamen temizlenir. Diske yazılmaz, dosyaya aktarılmaz.
- **Kayıt alanları:** `zaman` (saat:dakika:saniye), `olay kodu`, `kısa açıklama`, `önem` (bilgi / uyarı / güvenlik). Mesaj içeriği, oda sırrı, anahtar, SAS kodu veya dosya yolu **asla** yazılmaz.
- **Olaylar:**
  - Oda oluşturuldu / Odaya katılma istendi
  - Bağlantı kuruldu / Bağlantı yeniden kuruluyor / Bağlantı kesildi
  - SAS istendi / SAS onaylandı / SAS reddedildi (takma ad ve rol ile)
  - Katılımcı katıldı / Katılımcı ayrıldı
  - Grup anahtarı döndürüldü (yeni üyelik dönemi)
  - Oturum kapatıldı; geçici veriler temizlendi
- **Veri kaynağı:** `secretchat/room.py` içindeki mevcut callback'ler (`on_sas`, `on_members`, `on_connection_state`, `status_cb`) ve `SessionController` sinyalleri. Çekirdeğe yalnızca gerekiyorsa `on_security_event(code, text)` geri çağırması eklenir; kripto mantığı değiştirilmez.
- **UI:** `QListWidget` içinde saat + önem ikonu (metin/renk dışında sembol: `ℹ`, `⚠`, `⛨`) + açıklama; en yeni kayıt altta, otomatik kaydırma; "Günlüğü temizle" düğmesi (yalnızca görünümü temizler). Kayıt yoksa "Bu oturumda henüz güvenlik olayı yok." mesajı.

### Değişecek dosyalar
- `desktop/services/session_controller.py` (olay toplama, `security_event = Signal(str, str, str)`, `clear_security_log`, oturum kapanışında sıfırlama)
- `secretchat/room.py` (gerekirse olay callback'i; mevcut davranış korunur)
- `desktop/windows/main_window.py` (güvenlik sayfası kartları + günlük listesi)
- `desktop/styles/dark.qss`, `desktop/styles/light.qss`
- `tests/test_session_controller.py`, yeni `tests/test_ui_security_status.py`

### Kabul kriterleri
- Oturum açıkken SAS onayı, katılımcı katılma/ayrılma ve anahtar rotasyonu olayları günlükte anlık görünür.
- Oturum kapanınca günlük ve özet sıfırlanır; başka odaya geçince önceki kayıtlar görünmez.
- Günlükte mesaj metni, anahtar, oda sırrı bulunmaz (testte özel bir mesaj gönderilip log çıktısında geçmediği doğrulanır).
- Oturum yokken sayfa boş görünmez; durum ve kısa açıklama görünür.

---

## İstek 3 — Oda oluştururken yanlış "Bağlantı kesildi" durumu (hata düzeltmesi)

### Belirti
Uygulamaya girilir, hiçbir şey yapılmadan "Odayı oluştur" düğmesine basılır. Kısa süreliğine durum çubuğunda/bağlantı alanında şu görünür:

> "Durum: Bağlantı kesildi · Kaynak: çekirdek MQTT/TLS relay üzerinden şifreli zarf taşınır; P2P bu sürümde etkin değil. Ayrıntı: bağlantı kesildi"

Biraz bekledikten sonra oda normal şekilde açılır.

### Kök neden (doğrulandı)
1. `secretchat/signaling.py` → `_try_connect()` ilk broker'a bağlanırken `client.loop_start()` sonrası `self._connected.wait(timeout)` bekler (varsayılan `timeout=12.0` sn). İlk broker (varsayılan broker) yanıt vermezse zaman aşımına uğrar; `client.loop_stop()` ve `client.disconnect()` çağrılır.
2. Bu kapatma paho'nun `_on_disconnect` callback'ini tetikler. `_on_disconnect` içinde `self._intentional_stop` set edilmediği için `"broker bağlantısı kesildi"` status'u yayılır; `was_connected` `False` olsa bile en sonda `self._set_state(STATE_DISCONNECTED, "bağlantı kesildi")` çağrılır.
3. `SessionController` bu durumu `connection_state_changed("disconnected", "bağlantı kesildi")` olarak UI'ya iletir. `MainWindow._on_connection_state_changed` hem `connection_detail` etiketini günceller hem de bu çok satırlı metnin tamamını `statusBar().showMessage(...)` ile 8 saniye gösterir.
4. `SignalingChannel.start()` döngüsü yedek broker'a geçer; o bağlanınca `STATE_CONNECTED` yayılır ve oda açılır. Kullanıcı geçici olarak yanıltıcı "Bağlantı kesildi" mesajını görür.

Yani hata, hiç kurulmamış bir bağlantının "kesildi" gibi raporlanmasından ve UI'da çok satırlı teknik metnin durum çubuğuna basılmasından kaynaklanıyor. Ayrıca her başarısız broker denemesi tam `timeout` (12 sn) beklediği için oda gecikmeli açılıyor.

### Düzeltme
**`secretchat/signaling.py`**
- `_on_disconnect` yalnızca şu durumlarda `STATE_DISCONNECTED` yayınlasın:
  - kasıtlı `stop()` sırasında (mevcut davranış: `"kapatıldı"`), veya
  - daha önce gerçekten bağlanılmış (`was_connected=True`) bir bağlantı koptuğunda (yeniden bağlanma akışı).
- Hiç bağlanılmamış denemenin istemcisi kapatıldığında (`was_connected=False`, kasıtlı değil) status/durum yayınlanmasın; deneme sessizce başarısız sayılsın.
- Deneme sırasında `client`'ın `_on_disconnect`'i `_try_connect`'in kendi kapatmasından tetiklenebiliyorsa, başarısız deneme istemcileri için bir "yok say" işareti tutulsun (ör. `_suppress_disconnect` kümesi veya istemci üzerinde `_failed_attempt` bayrağı) ve `_on_disconnect` bunu ilk satırda kontrol etsin.
- `start()` yalnızca tüm broker denemeleri başarısız olunca `STATE_DISCONNECTED` ("tüm broker denemeleri başarısız") yayınlasın. Denemeler arasında durum `STATE_CONNECTING` kalmalı; deneme sırası ayrıntısı ör. `"broker 2/3"` şeklinde `detail` alanında verilebilir.
- Soğuk başlatma gecikmesi için: her denemeye ayrılan süre gözden geçirilsin (ör. hızlı bir TCP/TLS ön kontrolü veya ilk deneme için daha kısa süre); en azından UI'da "Bağlanıyor… (1/3)" ilerlemesi görünsün. Toplam bağlanma süresi kullanıcıyı bekletmeyecek şekilde ayarlanır; başarılı broker bulunur bulunmaz oda açılır.

**`desktop/windows/main_window.py`**
- `_on_connection_state_changed`: durum çubuğuna çok satırlı `connection_detail` metni değil, kısa tek satırlık durum yazılsın:
  - `reconnecting` → "Bağlantı yeniden kuruluyor…"
  - `disconnected` → "Bağlantı kesildi"
  - `connected` → durum çubuğuna ek mesaj gerekmez; `connection_detail` etiketi güncellenir.
- `connection_detail` etiketi ("Bağlantı durumu" sayfası) çok satırlı ayrıntıyı göstermeye devam eder; orada "Durum / Taşıma / Ayrıntı" satırları düzgün biçimde kalır.
- Oda oluşturma sırasında durum çubuğunda "Oda oluşturuluyor…" → "Bağlanıyor…" → "Oda hazır" akışı görünür; arada "Bağlantı kesildi" görünmez.

**`desktop/services/session_controller.py`**
- Gerekirse aynı `(state, detail)` çiftinin art arda iki kez yayınlanmasını engelleyen küçük bir tekilleştirme eklensin (aynı durum tekrar UI'ya gitmesin).

### Testler
- Yeni birim testi (`tests/test_signaling_connect.py` veya mevcut protokol testleri): sahte istemci ile birinci broker denemesi başarısız (`_on_disconnect` tetiklenir), ikinci deneme başarılı → yayınlanan durumlar `["connecting", ..., "connected"]` olmalı ve `"disconnected"` **hiç** yayınlanmamalı.
- Tüm broker denemeleri başarısız olduğunda `"disconnected"` tam bir kez yayınlanmalı.
- Kurulu bağlantı koptuğunda `"reconnecting"` → başarılı yeniden bağlanmada `"connected"`, tüm denemeler bitince `"disconnected"` akışı korunmalı (mevcut testler).
- UI testi: `_on_connection_state_changed("disconnected", ...)` çağrıldığında `statusBar().currentMessage()` tek satırlık kısa mesaj olmalı; `connection_detail` etiketi ayrıntıyı göstermeli.
- Mevcut çevrimdışı test paketi (`SKIP_NET=1 .\.venv\Scripts\python.exe -m pytest -q`) ve canlı MQTT/TLS testleri tekrar geçmeli.

### Kabul kriterleri
- "Odayı oluştur" tıklandığında ilk broker başarısız olsa bile arada "Bağlantı kesildi" mesajı görünmez; oda açılır.
- Gerçek bir kopmada kullanıcı yine "Bağlantı kesildi" / "Yeniden bağlanıyor…" bilgisini görür (bu davranış kaybolmaz).

---

## İstek 4 — Ayarlar sayfası: seçim kontrolü, yazı tipi boyutu ve Google Fonts

### Mevcut durum
- `desktop/windows/main_window.py` → `_populate_card("settings")`: dış kart başlığı "Görünüm"; içinde `QGroupBox("Görünüm")`, `QGroupBox("Bildirimler")`, `QGroupBox("Gizlilik")` var. İçteki ilk grup başlığı dış başlıkla aynı → başlık tekrarı.
- Bildirim seçenekleri Qt'nin varsayılan `QCheckBox`'ı; gösterge (indicator) düz kare, işaretli durum yalnızca renkle belirtiliyor; koyu temada işaretsiz kutu ile zemin neredeyse aynı, açık temada da seçim zor okunuyor.
- Yazı tipi boyutu veya yazı tipi ailesi seçeneği yok. QSS dosyalarında `font-size: 14px`, `font-family: "Segoe UI"` sabit.

### Hedef
- Ayarlar sayfası düzenli gruplanmış olsun; seçim kontrolü koyu ve açık temada net, modern görünsün.
- Kullanıcı yazı tipi boyutunu ve (Google Fonts kataloğundan) yazı tipi ailesini seçebilsin; seçim kalıcı olsun ve anında uygulansın.

### A. Seçim kontrolü (toggle switch)
- Yeni `desktop/widgets/toggle_switch.py`: `QAbstractButton` tabanlı özel `ToggleSwitch` bileşeni (veya özel `QCheckBox` alt sınıfı).
  - Boyut ~44×24 px; yuvarlatılmış ray + daire başlık (knob).
  - Kapalı: nötr ray (`#2A2433` / `#D9D2E0`), başlık solda, soluk.
  - Açık: belirgin mor ray (`#8E4DE0` / `#75439A`), başlık sağda, içinde açık renkli onay işareti (`✓` çizimi); yani durum hem renk hem konum hem ikonla anlaşılır.
  - Klavye: Space/Enter ile değişim, belirgin odak çerçevesi (`:focus`), `setAccessibleName`, `setAccessibleDescription` ("Açık"/"Kapalı"), `setCheckable(True)`.
  - Sağ tarafta veya yanında durum metni ("Açık" / "Kapalı") seçenek etiketinin altında/yanında gösterilir.
- Bildirim seçenekleri bu bileşene geçirilir; `QSettings` anahtarları (`notifications/enabled`, `notifications/hide_preview`) korunur.
- Koyu ve açık tema renkleri ayrı ayrı kontrol edilir; `tests` içinde her iki temada da bileşenin oluştuğu, toggle edildiği ve ayarın kaydedildiği doğrulanır.

### B. Ayarlar yerleşimi
- Dış kart başlığı "Ayarlar" veya "Tercihler" olarak netleştirilir; iç gruplar:
  1. **Görünüm** — Tema (Koyu/Açık), Yazı tipi ailesi, Yazı tipi boyutu.
  2. **Bildirimler** — Masaüstü bildirimleri (toggle), Bildirimde içerik gizle (toggle).
  3. **Gizlilik** — Bilgilendirme metni + "Karşılama ve gizlilik bilgisini yeniden göster" düğmesi.
- "Görünüm" başlığı iki kez görünmeyecek; tema düğmesi yerine iki seçenekli `QButtonGroup`/segment kontrol (Koyu | Açık) düşünülebilir; mevcut `theme_button` testlerini kırmamak için düğme davranışı korunur veya testler güncellenir.

### C. Yazı tipi boyutu
- `QSettings`: `appearance/font_size` (varsayılan 14 px, aralık 12–18 px, 1 px adım).
- UI: `QComboBox` ("12 px" … "18 px") veya değer gösteren `QSlider` + etiket; erişilebilir adlar.
- Uygulama: tema QSS yüklendikten sonra ek bir stil katmanı (`app.setStyleSheet(qss + font_override)`) veya merkezi `apply_appearance()` ile tüm uygulamaya anında uygulanır (`QWidget { font-size: Npx; }`). Alt alta pencereler/diyaloglar da etkilenir.
- Boyut değişikliği pencereyi yeniden başlatmadan çalışır; yeniden açılışta korunur.

### D. Google Fonts entegrasyonu
- Yeni `desktop/services/font_service.py` (UI'dan bağımsız, test edilebilir):
  - **Katalog:** Google Fonts web servisi üzerinden font listesi alınır (ör. `https://fonts.google.com/metadata/fonts` JSON'u veya `https://www.googleapis.com/webfonts/v1/webfonts` — API anahtarı gerektirmeyen herkese açık uç nokta tercih edilir). Başarısız olursa önbellekteki katalog kullanılır; o da yoksa yalnızca sistem fontları listelenir.
  - **İndirme:** Seçilen aile için Google Fonts CSS2 API'si (`https://fonts.googleapis.com/css2?family=...`) çağrılır; dönen `.ttf`/`.woff2` bağlantılarından masaüstü PySide6'nın yükleyebileceği TTF dosyaları (Regular + Bold en az) indirilir.
  - **Önbellek:** `QStandardPaths.writableLocation(AppDataLocation)/fonts/<aile>/` altında saklanır; uygulama yeniden açıldığında ağa çıkmadan kullanılır. İndirme arka plan iş parçacığında yapılır, UI donmaz.
  - **Yükleme:** `QFontDatabase.addApplicationFont(path)` ile kaydedilir; aile adı döndürülür.
  - **Gizlilik notu (Ayarlar sayfası):** "Yazı tipi indirildiğinde Google Fonts sunucularına ağ isteği yapılır; seçim ve indirilen dosyalar bu cihazda saklanır. Çevrimdışıysan sistem fontu kullanılır."
  - **Hata yönetimi:** İndirme başarısız/geçersizse kullanıcıya dosya yolu veya ham istisna göstermeden "Yazı tipi indirilemedi; mevcut yazı tipi korundu." mesajı verilir; seçim değişmez.
- `QSettings`: `appearance/font_family` (varsayılan `Segoe UI` / sistem varsayılanı).
- UI: `QComboBox` arama destekli olabilir (`setEditable(True)` + tamamlayıcı filtre) veya yeterli sayıda popüler font + "Tümünü getir" düğmesi; yükleme sırasında "İndiriliyor…" durumu. Test ortamında ağ kapalıyken sistem fontlarıyla çalışır.
- Alternatif olarak istenirse ağ isteği olmadan birkaç açık kaynak font (ör. Inter, JetBrains Mono) uygulamayla paketlenebilir; ancak kullanıcı açıkça Google Fonts entegrasyonu istedi, bu nedenle katalog + indirme + önbellek akışı esas alınır.

### Değişecek dosyalar
- Yeni: `desktop/widgets/__init__.py`, `desktop/widgets/toggle_switch.py`, `desktop/services/font_service.py`
- `desktop/windows/main_window.py` (ayarlar sayfası, tema + font uygulama yardımcıları)
- `desktop/main.py` (kayıtlı fontu başlangıçta yükleme/uygulama)
- `desktop/styles/dark.qss`, `desktop/styles/light.qss`
- `tests/test_ui_welcome_settings_connection.py`, yeni `tests/test_font_service.py`

### Kabul kriterleri
- Koyu ve açık temada toggle switch'in açık/kapalı durumu renk, konum ve onay işaretiyle net ayrılır; klavye ile kullanılabilir ve ekran okuyucu adları doğru.
- Ayarlar sayfasında yinelenen "Görünüm" başlığı yok; üç grup düzenli.
- Yazı tipi boyutu değiştirilince tüm arayüz anında güncellenir ve yeniden başlatmada korunur.
- Google Fonts'tan seçilen bir aile indirilip uygulanır, önbelleğe alınır; çevrimdışıyken önbellek/sistem fontu ile çalışır; başarısız indirmede güvenli hata mesajı verilir.

---

## İstek 5 — Sohbet ekranı: emoji, fotoğraf ve mesaj işlemleri

### Mevcut durum
- `desktop/windows/main_window.py` → aktif oturum görünümünde üst çubukta `Düzenle`, `Sil`, `Fotoğraf`, `Oturumdan ayrıl` düğmeleri yan yana.
- Yazma alanında yalnızca `QLineEdit` ve `Gönder` düğmesi var; emoji açacak düğme veya emoji seçici yok. Depoda eski Tk dönemine ait `emoji_picker.py` kaldırılmış durumda (`secretchat/emoji_picker.py` yok).
- `Düzenle`/`Sil` yalnızca listede mesaj seçilince etkinleşiyor; üst çubukta sürekli kalabalık oluşturuyor.
- Kendi mesaj balonu (`messageBubbleMine`) sağ kenara yakın ve dar; kısa mesajlarda iç boşluk yetersiz.

### Hedef
- Günlük sohbet arayüzü sade olsun: yazma alanında emoji ve fotoğraf ikonları; mesaja özel işlemler mesajın yanında/bağlam menüsünde.
- Emoji seçip mesaja ekleme ve fotoğraf gönderme akışı fareyle ve klavyeyle erişilebilir olsun.

### A. Yazma alanı (composer)
- Yatay düzen: `[😊 emoji düğmesi] [QLineEdit mesaj alanı] [📷 fotoğraf düğmesi] [Gönder]`.
- Emoji ve fotoğraf düğmeleri: yazı yerine ikon (metin tabanlı simge veya SVG/QPixmap ile çizilmiş ikon), ~36×36 px, yuvarlatılmış, hover/focus durumları belirgin; `toolTip` ("Emoji ekle", "Fotoğraf gönder") ve `accessibleName` ("Emoji seç").
- Üst çubuktaki `Fotoğraf` yazı düğmesi kaldırılır; işlevi composer'daki ikon düğmeye taşınır (`_pick_and_send_image` bağlantısı korunur).
- `QLineEdit` çevresinde küçük komşu düğme düzeni; `returnPressed` ile gönderme korunur.

### B. Emoji seçici
- Yeni `desktop/widgets/emoji_picker.py`:
  - Emoji düğmesine basınca yazma alanının hemen üstünde açılan `QFrame`/`QDialog` (frameless popup, `Qt.Popup`); dışarı tıklayınca veya `Esc` ile kapanır.
  - Kategoriler (Gülümsemeler, El hareketleri, Kalpler, Hayvanlar, Yiyecek, Nesneler, Semboller) + üstte arama kutusu (Türkçe/İngilizce anahtar kelimeler) ve "Son kullanılanlar" satırı (yalnızca RAM'de, oturum/uygulama kapanınca temizlenir).
  - Izgara düzeninde düğmeler; tıklanınca emoji `QLineEdit.insert()` ile imlecin bulunduğu konuma eklenir, popup kapanmazsa ardışık ekleme yapılabilir (kapatma davranışı net: tek seçimde kapan veya `Shift`/sabit düğmeyle açık kal).
  - Emoji listesi yerel bir sabit veri dosyasından gelir (ağ gerekmez, UTF-16 dışı sorun yok; `QFont` emoji fallback'i Windows'ta Segoe UI Emoji ile çalışır). Sınıf sayısı başlangıçta ~300–500 popüler emoji ile sınırlı tutulur.
  - Klavye erişimi: popup açılınca odak arama kutusunda, ok tuşları ile gezinme, `Enter` ile seçim, `Esc` ile kapatma.

### C. Düzenle / Sil: hover ikonları ve sağ tık menüsü
- Üst çubuktaki `Düzenle` ve `Sil` düğmeleri kaldırılır.
- Kendi mesaj satırına (`mine=True`) fareyle gelindiğinde (`enterEvent`/`leaveEvent` veya `eventFilter`) balonun yanında küçük ikon düğmeler görünür: `✎` (Düzenle) ve `🗑`/çöp kutusu simgesi (Sil). Yalnızca kendi mesajlarında; sistem/karşı taraf mesajlarında görünmez.
- Sağ tık bağlam menüsü (`QMenu`, `ContextMenuPolicy.CustomContextMenu`): kendi metin mesajlarında `Düzenle`, `Sil`, `Kopyala`; fotoğraf mesajlarında `Sil`, `Kopyala`/`Açıklamayı kopyala` (fotoğraf düzenlenemez kuralı korunur); karşı taraf mesajlarında en az `Kopyala`.
- Mevcut onay diyaloğu ("Bu mesajı tüm katılımcılar için silmek istiyor musunuz?") ve `QInputDialog` ile düzenleme akışı korunur.
- Seçili mesaj durumuna göre etkinleştirme mantığı (`_on_message_selection_changed`) hover menüsüyle uyumlu hale getirilir; klavyeyle de erişim için sağ tık menüsü `Menu` tuşu/`Shift+F10` ile açılabilmeli.
- `Oturumdan ayrıl` üst çubuktan alınır; sol "Oda bilgisi" panelinin altına (veya gizlilik kartının üstüne) sakin bir `secondaryButton` olarak yerleştirilir. Üst çubukta yalnızca oda başlığı ve gerekli durum kalır.

### D. Mesaj balonu yerleşimi
- `messageBubbleMine` / `messageBubble`: `maximumWidth` 560 kalabilir; kısa mesajlarda balonun iç boşluğu (padding) artırılır, `wordWrap` ile satır sonu düzgün kırılır; sağdan/soldan sabit güvenli boşluk (`row_layout.setContentsMargins`) verilir.
- Kendi balonlarında `Sen` etiketi ve mesaj metni arasındaki dikey boşluk dengelenir; tek satırlık mesajlar sıkışık görünmez.
- Zaman/okundu gibi ek özellik eklenmez (kapsam dışı).

### Değişecek dosyalar
- Yeni: `desktop/widgets/emoji_picker.py`, `desktop/widgets/message_actions.py` (hover ikon düğmeleri/bağlam menüsü yardımcıları)
- `desktop/windows/main_window.py` (composer düzeni, üst çubuk temizliği, balon çizimi, bağlam menüsü)
- `desktop/styles/dark.qss`, `desktop/styles/light.qss` (ikon düğmeler, popup, balon boşlukları)
- `tests/test_ui_welcome_settings_connection.py` veya yeni `tests/test_ui_chat_composer.py`

### Kabul kriterleri
- Yazma alanında emoji ve fotoğraf ikon düğmeleri görünür; emoji seçilince imlecin olduğu yere eklenir; fotoğraf ikonu mevcut fotoğraf seçme/gönderme akışını açar.
- Üst çubukta `Düzenle`, `Sil`, `Fotoğraf` yazılı düğmeleri yoktur; `Oturumdan ayrıl` uygun yerde durur.
- Kendi mesajına hover'da düzenle/sil ikonları ve sağ tıkta bağlam menüsü çalışır; fotoğraf mesajında düzenleme yoktur; silme onayı korunur.
- Balonlar dar pencerede (820×560) taşmadan ve sıkışmadan görünür.
- Mevcut oturum kapanış temizliği (mesaj listesi, günlük, giriş alanı) bozulmaz.

---

## Uygulama sırası ve kilometre taşları

1. **M1 — Bağlantı hatası düzeltmesi (İstek 3):** `signaling.py` + UI durum çubuğu + testler. En yüksek kullanıcı etkisi; diğer işlerden bağımsız.
2. **M2 — Sohbet ekranı (İstek 5):** composer ikonları, emoji seçici, hover/sağ tık işlemleri, üst çubuk temizliği, balon boşlukları.
3. **M3 — Ayarlar (İstek 4):** toggle switch, başlık düzeni, yazı tipi boyutu, Google Fonts servisi.
4. **M4 — Güvenlik günlüğü (İstek 2):** `SessionController` olay toplama, güvenlik sayfası kartları + günlük.
5. **M5 — Hakkında (İstek 1):** sürüm sabiti, çalışma özeti, GitHub bağlantısı.
6. **M6 — Doğrulama ve paket:** çevrimdışı/tam testler, `build_exe.bat`, yeni sürüm notu; yeni Windows paketi yalnızca kullanıcı isterse etiketlenip GitHub Releases'e yüklenir.

## Test ve doğrulama matrisi

| Alan | Otomatik | Elle (beta smoke) |
|---|---|---|
| Bağlantı durumu | Sahte istemci ile broker failover testi; `disconnected` yayınlanmadığı doğrulanır | Gerçek ağda "Odayı oluştur" ile ilk açılış |
| Emoji/fotoğraf ikonları | Composer düğmeleri, emoji ekleme, fotoğraf seçme çağrısı | Koyu/açık temada görsel kontrol |
| Hover/sağ tık | Bağlam menüsü eylemleri, fotoğraf düzenleme engeli | Gerçek fare hover, `Shift+F10` |
| Toggle switch/font | Koyu/açık temada durum ve QSettings kalıcılığı; font servisi sahte ağla | Gerçek font indirme ve yeniden başlatma |
| Güvenlik günlüğü | SAS/üye/anahtar olayları, oturum kapanışında temizlik, içerik sızmaması | Canlı iki istemci ile olay akışı |
| Hakkında | Sürüm, GitHub bağlantısı, taşma testi | Görsel kontrol |
| Genel | `SKIP_NET=1 .\.venv\Scripts\python.exe -m pytest -q` ve tam `pytest -q` | `docs/beta-smoke-test.md` |

## Sınırlar ve ilkeler

- Mevcut `plan.md` ve `C:\Users\Berke\Desktop\plan.md` dosyalarına bu plan kapsamında dokunulmaz.
- Kişi listesi, kaydedilen mesajlar veya varsayılan kalıcı sohbet geçmişi eklenmez.
- Güvenlik günlüğü RAM tabanlıdır; mesaj içeriği, anahtar, oda sırrı veya dosya yolu yazılmaz.
- Google Fonts indirmesi kullanıcı seçimiyle ve ağ isteği yapıldığı belirtilerek çalışır; çevrimdışı geri dönüş zorunludur.
- Kripto/iletişim çekirdeğinin mevcut güvenlik davranışı korunur; UI değişiklikleri `desktop/` katmanında kalır.
- Her kilometre taşı ayrı ve küçük Git commit'i; tamamlanınca test sonuçları ve ekran görüntüleriyle doğrulanır.
- Yeni sürüm etiketi/Release yayını, kullanıcı ayrıca istemedikçe bu planın kapsamında değildir.

## Açık kararlar (varsayılanlar uygulanır)

- **Güvenlik durumu:** Varsayılan olarak anlık günlük sistemi uygulanır; kullanıcı sonradan "kaldır" derse navigasyondan çıkarılır.
- **Emoji seçici:** Yerel sabit emoji kataloğu (ağsız, RAM'de son kullanılanlar). Harici emoji paketi bağımlılığı eklenmez.
- **Google Fonts:** Önce popüler aileler + arama ile tüm katalog; indirilen fontlar cihazda önbelleğe alınır.
- **Lisans:** Depoda `LICENSE` olmadığı için Hakkında sayfasında belirli bir lisans adı yazılmaz; istenirse `LICENSE` ekleme ayrı iş olarak yapılır.
