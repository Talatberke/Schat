# Uygulama Güvenlik ve Mantık Denetim Planı

Bu rapor, `C:\Users\Berke\Desktop\Schat` projesinin salt-okunur (read-only) kaynak kodu ve mimari güvenlik/mantık denetimi sonucunda hazırlanmıştır. Denetim kapsamında hiçbir kaynak kod, yapılandırma dosyası veya betik değiştirilmemiş, yalnızca bu `plan.md` dosyası oluşturulmuştur.

---

## 1. Kapsam ve Saldırı Yüzeyi Özeti

### İncelenen Dosyalar
- **Çekirdek Kriptografi, Ağ ve Oturum Katmanı (`secretchat/`):**
  - `secretchat/crypto.py` (satır 1–207)
  - `secretchat/security.py` (satır 1–86)
  - `secretchat/config.py` (satır 1–82)
  - `secretchat/messages.py` (satır 1–246)
  - `secretchat/signaling.py` (satır 1–386)
  - `secretchat/media.py` (satır 1–163)
  - `secretchat/storage.py` (satır 1–92)
  - `secretchat/p2p.py` (satır 1–171)
  - `secretchat/honeypot.py` (satır 1–227)
  - `secretchat/nicknames.py` (satır 1–61)
  - `secretchat/stun.py` (satır 1–102)
  - `secretchat/room.py` (satır 1–1277)
- **Masaüstü Arayüz ve Servis Katmanı (`desktop/`):**
  - `desktop/main.py` (satır 1–62)
  - `desktop/services/font_service.py` (tümü)
  - `desktop/services/session_controller.py` (satır 140–401)
  - `desktop/services/chat_export.py` (satır 1–94)
  - `desktop/widgets/toggle_switch.py` (tümü)
  - `desktop/widgets/message_actions.py` (tümü)
  - `desktop/widgets/icons.py` (tümü)
  - `desktop/widgets/effects.py` (tümü)
  - `desktop/widgets/controls.py` (tümü)
  - `desktop/windows/main_window.py` (tümü)
  - `desktop/windows/welcome_dialog.py` (satır 1–89)
  - `desktop/styles/dark.qss` ve `desktop/styles/light.qss` (tümü)
- **Bağımlılık Dosyaları:**
  - `requirements.txt` ve `requirements-lock.txt` (tümü)

### İncelenemeyen / Doğrulanamayan Dosyalar (`Doğrulanamadı`)
- `main.py` (kök dizin) — `Doğrulanamadı`
- `build_exe.bat`, `build_exe.sh`, `Schat.spec` — `Doğrulanamadı`
- `desktop/widgets/emoji_picker.py` — `Doğrulanamadı`
- `desktop/services/session_controller.py` (satır 1–139) — `Doğrulanamadı`
- `tools/`, `.github/` dizinleri — `Doğrulanamadı`
- `requirements-dev.txt` — `Doğrulanamadı`

### Giriş Noktaları (Attack Surface / Entry Points)
1. **Herkese Açık MQTT Sinyalleşme Aracıları (`secretchat/signaling.py:34-40`):** `broker.emqx.io:8883`, `test.mosquitto.org:8883`, `broker.emqx.io:8084` üzerinden kimlik doğrulamasız `sc/v4/{code}/ctrl` ve `sc/v4/{code}/data` konuları.
2. **Protokol Zarfı İşleyicileri (`secretchat/room.py`):** `Host._on_hello`, `Host._on_hb_ack`, `Host._on_bye`, `Client._on_hello_back`, `Client._on_members` ve şifreli veri kanalı mesajları.
3. **Medya Çözümleme (`secretchat/media.py`):** Gelen görsel bayt dizilerinin magic byte kontrolü ve Pillow ile açılması.
4. **Dışa Aktarma ve Disk Logları (`desktop/services/chat_export.py`, `secretchat/storage.py`, `secretchat/honeypot.py`):** Düz metin sohbet dışa aktarma ve güvenlik günlükleri.
5. **Harici Ağ İstekleri (`desktop/services/font_service.py`, `desktop/windows/main_window.py`):** Google Fonts HTTPS uç noktalarına (`fonts.google.com`, `fonts.googleapis.com`, `fonts.gstatic.com`) yapılan istekler.

### En Kritik Risk Alanları
1. **El Sıkışma (Handshake) ve Tekrar Oynatma (Replay) Koruması:** `HELLO` ve `MEMBERS` mesajlarında zaman damgası tazelik (`_ts_fresh`) ve epoch monotonluk denetimlerinin eksik olması; aynı `nick` ile bekleyen el sıkışmanın üzerine yazılabilmesi (DoS/durum bozulması).
2. **Hız Sınırlayıcı (Rate Limiter) Atlatma ve Yanlış Anahtarlama:** `KeyedRateLimiter.allow()` dolduğunda tüm kovaların toplu temizlenmesi ve istemci tarafında kimlik bağlaması doğrulanmadan önce `payload.sender` ile sınırlama yapılması.
3. **Düşük Oda Kodu Entropisi ve Kimlik Doğrulamasız Genel Röleler:** 5 karakterli oda kodunun ($31^5$) düz metin MQTT konu yolunda yer alması.
4. **Kırık WebSocket Yedek Bağlantısı ve Eksik `None` Kontrolleri:** `WS_BROKER:8084` için `transport="websockets"` tanımlanmamış olması ve `self.channel.publish` çağrılarında `None` koruması eksiklikleri.

---

## 2. Bulgu Envanteri

| ID | Öncelik | Kategori | Konum (dosya:satır) | Durum | Özet |
| :--- | :--- | :--- | :--- | :--- | :--- |
| SEC-001 | Yüksek | El Sıkışma / Replay | `secretchat/room.py:544-575` | Açık | `Host._on_hello` içinde `ts` alanı imzalanmıyor ve `_ts_fresh` kontrolü yapılmıyor |
| SEC-002 | Yüksek | Durum Bütünlüğü / DoS | `secretchat/room.py:660-662` | Açık | Bekleyen el sıkışma kontrol edilmeden `nick` anahtarıyla anahtar/transcript üzerine yazılıyor |
| SEC-003 | Yüksek | Replay / Bütünlük | `secretchat/room.py:1151-1180` | Açık | `Client._on_members` zaman damgası (`ts`) tazelik veya epoch monotonluk kontrolü yapmıyor |
| SEC-004 | Yüksek | DoS / Hız Sınırlama | `secretchat/security.py:69-76` | Açık | `KeyedRateLimiter.allow` kapasite dolunca tüm kovaları `clear()` ile sıfırlıyor |
| SEC-005 | Orta | Hız Sınırlama / Yetki | `secretchat/room.py:1191`, `1213-1216` | Açık | İstemci tarafında hız sınırı kimlik doğrulamadan önce doğrulanmamış `payload.sender` ile anahtarlanıyor |
| SEC-006 | Orta | Kriptografi / Entropi | `secretchat/config.py:27-28`, `secretchat/signaling.py:34-40` | Açık | 5 karakterli oda kodu ($31^5$) ve kimlik doğrulamasız genel MQTT röleleri |
| SEC-007 | Orta | Kullanımdan Kalkmış Kripto | `secretchat/crypto.py:72-83` | Açık | `derive_room_key` deterministik fonksiyonu hâlâ dışa açık (DEPRECATED) |
| SEC-008 | Orta | Kriptografi / Girdi Doğrulama | `secretchat/crypto.py:134-141` | Açık | `ecies_decrypt` dilimleme öncesi minimum uzunluk kontrolü yapmıyor |
| SEC-009 | Orta | Gizlilik / Metadata Sızıntısı | `secretchat/room.py:487-495`, `1007-1008` | Açık | `ANNOUNCE` ve `KEEPALIVE` mesajları düz metin `nick` ve `room_code` yayınlıyor |
| SEC-010 | Orta | MitM / UX Güvenliği | `secretchat/room.py:1055-1109` | Açık | `Client._on_hello_back` kendi içinde gelen anahtarı doğruluyor; aktif MitM tamamen manuel SAS'a bağlı |
| SEC-011 | Orta | Ağ / Erişilebilirlik | `secretchat/signaling.py:34-37`, `85-95` | Açık | `WS_BROKER:8084` yedek bağlantısında `transport="websockets"` eksik |
| SEC-012 | Orta | Çalışma Zamanı Hatası / Yarış | `secretchat/room.py:663`, `705`, `1112-1120` | Açık | `self.channel is None` kontrolleri eksik ve `member_pubs.get(nick)` kilit dışında okunuyor |
| SEC-013 | Orta | Medya Doğrulama | `secretchat/media.py:133-135` | Açık | `decode_image_bytes` magic byte kontrolünden sonra `pass` çalıştırıp geçersiz veriyi reddetmiyor |
| SEC-014 | Düşük | Gizlilik / Kalıcı Veri | `desktop/services/chat_export.py:71-94`, `secretchat/storage.py:35-66` | Açık | Düz metin sohbet dışa aktarma ve `ChatStore.append` içinde TOCTOU yarış durumu |
| SEC-015 | Düşük | Gizlilik / Loglama / Yarış | `secretchat/honeypot.py:133`, `144-156`, `195-202` | Açık | Diskte kalıcı log dosyası, kilitsiz `reset()` ve tekil `_last_alert_key` |
| SEC-016 | Düşük | Gizlilik / Harici İstek | `desktop/windows/main_window.py`, `desktop/services/font_service.py` | Açık | Google Fonts istekleri kullanıcı IP ve metadata bilgisini üçüncü tarafa sızdırabilir |
| SEC-017 | Düşük | Hata Yönetimi / Gözlemlenebilirlik | `secretchat/signaling.py`, `secretchat/room.py` | Açık | Geniş `except Exception: pass` blokları teşhis hatalarını gizliyor |
| SEC-018 | Düşük | Kriptografi / Bellek | `secretchat/room.py:187-189`, `861-863`, `1266-1273` | Açık | Değişmez Python `bytes` nesneleri bellekten sıfırlanmıyor (yalnızca referans koparılıyor) |
| SEC-019 | Düşük | Kriptografi / HKDF | `secretchat/crypto.py:51-54` | Açık | `_hkdf` fonksiyonu boş salt (`b""`) kullanıyor |
| SEC-020 | Düşük | Tedarik Zinciri | `requirements-lock.txt` | Açık | Sabitlenmiş paket sürümleri var ancak `--require-hashes` hash doğrulaması yok |
| SEC-021 | Düşük | Mantık / Ölü Kod | `secretchat/p2p.py`, `secretchat/stun.py`, `secretchat/room.py` | Açık | Kullanılmayan P2P/STUN modülleri, çift `sig` hesaplama ve uyumsuz callback aritesi |
| SEC-022 | Düşük | Dağıtım Güncelliği | `dist/Schat.exe` | Açık | `dist/Schat.exe` önceki UI ve güvenlik yamalarından sonra yeniden derlenmemiş (`Doğrulanamadı` — `build_exe.*` incelenmedi) |

---

## 3. Detaylı Bulgular ve Kök Neden Analizi

### [SEC-001] `Host._on_hello` İçinde İmzasız ve Tazelik Kontrolsüz Zaman Damgası
- **Seviye:** Yüksek
- **Konum:** `secretchat/room.py:544-575`
- **Sorun / Kök Neden:** `Host._on_hello`, imzayı `("t", "nick", "eph_pub", "id_pub", "nonce", "mid")` alanları üzerinde doğruluyor ancak `ts` alanını imzaya dahil etmiyor ve `_ts_fresh` kontrolü çağırmıyor.
- **İstismar veya Kırılma Senaryosu:** `_seen_tokens` önbelleği (`MAX_SEEN_TOKENS = 4096`) dolup döndüğünde, daha önce yakalanmış eski bir `HELLO` zarfı tekrar oynatılarak host tarafında yinelenen el sıkışma ve SAS onay bildirimleri tetiklenebilir.
- **Çözüm Talimatı:** `ts` alanını hem istemcinin `HELLO` imza payload'ına hem de host'un imza doğrulama alan listesine ekleyin. İmza doğrulamasından hemen önce/sonra `_ts_fresh(msg.get("ts"))` denetimini zorunlu kılın ve geçersiz/eski mesajları sessizce reddedin.

### [SEC-002] Bekleyen El Sıkışma Durumunun Aynı `nick` ile Üzerine Yazılması
- **Seviye:** Yüksek
- **Konum:** `secretchat/room.py:660-662`
- **Sorun / Kök Neden:** `Host._on_hello` içinde `self.member_pubs[nick]`, `self.session_keys[nick]` ve `self.pending_transcripts[nick]` değerleri, ilgili `nick` için hâlihazırda aktif veya bekleyen bir el sıkışma olup olmadığı kontrol edilmeden doğrudan yazılıyor.
- **İstismar veya Kırılma Senaryosu:** İlk meşru kullanıcı SAS onayını beklerken aynı `nick` ile `HELLO` gönderen başka bir taraf, ilk kullanıcının bekleyen oturum anahtarını ve transcript durumunu ezerek el sıkışmayı bozabilir (hizmet aksatma / durum karışıklığı).
- **Çözüm Talimatı:** El sıkışma durumlarını `nick` yerine benzersiz bir `handshake_id` veya `client_id_pub` parmak iziyle indeksleyin; aynı `nick` için zaten onaylanmış veya bekleyen aktif bir kayıt varsa ikinci talebi mevcut kaydı ezmeden reddedin.

### [SEC-003] `Client._on_members` Mesajlarında Tazelik ve Epoch Monotonluk Eksikliği
- **Seviye:** Yüksek
- **Konum:** `secretchat/room.py:1151-1180` (kaynak: `Host._broadcast_members` satır `803`)
- **Sorun / Kök Neden:** Host `MEMBERS` mesajına `"ts": time.time()` ekliyor ve istemci imzayı ve `room_key` şifre çözmesini doğruluyor; ancak `_ts_fresh(inner.get("ts"))` kontrolü ve artan bir sıra/epoch numarası denetimi yapılmıyor.
- **İstismar veya Kırılma Senaryosu:** Aynı `room_key` epoch'u altında yakalanmış eski bir `MEMBERS` mesajı tekrar oynatılarak istemcinin `self.members` ve `self._member_pubs` listeleri eski hâline geri döndürülebilir (rollback).
- **Çözüm Talimatı:** `MEMBERS` içine kesin artan bir `seq` / `version` sayacı ve zaman damgası ekleyin. İstemci tarafında `_ts_fresh(inner.get("ts"))` ve `seq > self._last_members_seq` şartlarını sağlamayan paketleri reddedin.

### [SEC-004] `KeyedRateLimiter.allow()` Kapasite Dolunca Tüm Kovaları Sıfırlıyor
- **Seviye:** Yüksek
- **Konum:** `secretchat/security.py:69-76` (kullanım: `secretchat/room.py:70`)
- **Sorun / Kök Neden:** `len(self._limiters) >= self.max_keys` (varsayılan 500, `room.py:70`'te 200) olduğunda `self._limiters.clear()` çağrılıyor.
- **İstismar veya Kırılma Senaryosu:** Farklı/sahte anahtarlar veya kimlikler üreterek tabloyu dolduran bir saldırgan, tüm meşru ve kötü niyetli eşlerin hız limit kovalarını aynı anda sıfırlayıp hız sınırlamasını tamamen etkisiz hâle getirebilir.
- **Çözüm Talimatı:** `clear()` yerine `collections.OrderedDict` tabanlı LRU (en az yakın zamanda kullanılan) tahliye veya yalnızca süresi dolmuş kovaları temizleyen bir yöntem uygulayın; aktif hız sınırları hiçbir koşulda topluca silinmemelidir.

### [SEC-005] İstemcide Doğrulanmamış `payload.sender` ile Hız Sınırlama
- **Seviye:** Orta
- **Konum:** `secretchat/room.py:1191`, `1213-1216` (karşılaştırma: Host `secretchat/room.py:876`)
- **Sorun / Kök Neden:** Host `_peer_limiter`'ı `"d:" + crypto.b64e(sid)` ile anahtarlarken, istemci kimlik bağlaması denetiminden (`1213-1216`) önce `"d:" + payload.sender` ile sınırlama yapıyor.
- **İstismar veya Kırılma Senaryosu:** Anahtar rotasyonundan önce oda anahtarına erişimi olan bir eş, başka bir üyenin takma adını `payload.sender` alanında kullanarak o üyenin hız limit kovasını tüketebilir ve meşru mesajlarının düşürülmesine yol açabilir.
- **Çözüm Talimatı:** İstemci tarafında hız sınırlama anahtarını kimlik bağlaması doğrulandıktan sonra doğrulanmış gönderici kimliğine (`sid` veya üye açık anahtar parmak izi) göre oluşturun.

### [SEC-006] Düşük Oda Kodu Entropisi ve Kimlik Doğrulamasız Genel MQTT Röleleri
- **Seviye:** Orta
- **Konum:** `secretchat/config.py:27-28`, `secretchat/signaling.py:34-40`, `386`
- **Sorun / Kök Neden:** `ROOM_CODE_LENGTH = 5` ve 31 karakterli alfabe yalnızca $31^5 = 28.629.151$ olasılık üretiyor. Varsayılan röleler kimlik doğrulaması ve sunucu taraflı sıkı hız sınırı olmayan genel MQTT sunucuları (`broker.emqx.io:8883`, `test.mosquitto.org:8883`, `broker.emqx.io:8084`).
- **İstismar veya Kırılma Senaryosu:** Herhangi bir gözlemci oda kodunu tahmin etmeye çalışabilir veya kodu bildiği anda `sc/v4/{code}/ctrl` ve `sc/v4/{code}/data` konularına abone olarak trafik metadatasını izleyebilir ya da gürültü enjekte edebilir.
- **Çözüm Talimatı:** Oda kodu uzunluğunu en az 8–10 karaktere çıkarın veya konu yolunda oda kodunun kendisi yerine tuzlanmış/türetilmiş bir konu özeti (HMAC/HKDF) kullanın. Kullanıcıları genel röle sınırları konusunda bilgilendirin ve özel/kimlik doğrulamalı broker desteğini öne çıkarın.

### [SEC-007] Kullanımdan Kalkmış `derive_room_key` Fonksiyonunun Hâlâ Dışa Açık Olması
- **Seviye:** Orta
- **Konum:** `secretchat/crypto.py:72-83`
- **Sorun / Kök Neden:** Belge dizgisinde `DEPRECATED` olarak işaretlenmiş olmasına rağmen, yalnızca oda kodundan deterministik SHA-256 anahtarı türeten `derive_room_key` hâlâ modülde erişilebilir durumda.
- **İstismar veya Kırılma Senaryosu:** Gelecekteki bir geliştirme veya yanlış kullanım durumunda oda kodu sızdığında tüm oturum trafiğinin çözülebilmesine zemin hazırlar.
- **Çözüm Talimatı:** Kod tabanında aktif bir çağrısı yoksa fonksiyonu kaldırın; geriye dönük uyumluluk testleri için gerekiyorsa modül dışına taşıyıp açıkça `DeprecationWarning` veya hata fırlatacak şekilde koruyun.

### [SEC-008] `ecies_decrypt` Girdi Uzunluğu Kontrolü Eksikliği
- **Seviye:** Orta
- **Konum:** `secretchat/crypto.py:134-141`
- **Sorun / Kök Neden:** `ecies_decrypt` fonksiyonu gelen veriyi dilimlemeden önce minimum uzunluk (`32 + ECIES_NONCE_LEN + 16`) kontrolü yapmıyor.
- **İstismar veya Kırılma Senaryosu:** Bozuk veya kısa bayt dizileri beklendiği gibi açık bir doğrulama hatası yerine beklenmeyen dilimleme veya alt seviye kriptografi istisnaları üretebilir.
- **Çözüm Talimatı:** Dilimleme öncesinde `if len(blob) < 32 + ECIES_NONCE_LEN + 16: raise ValueError(...)` kontrolü ekleyin.

### [SEC-009] `ANNOUNCE` ve `KEEPALIVE` Düz Metin Metadata Sızıntısı
- **Seviye:** Orta
- **Konum:** `secretchat/room.py:487-495`, `1007-1008`
- **Sorun / Kök Neden:** `_announce_loop` her `ANNOUNCE_POLL = 1.0` saniyede bir host takma adını, `room_code`, `eph_pub` ve `id_pub` alanlarını açık `data_topic` kanalına yayınlıyor (ayrıca istemci `announce=True` mesajlarını satır `1022`'de yok sayıyor). `Client._keepalive_loop` ise her 10 saniyede bir düz metin `nick` yayınlıyor.
- **İstismar veya Kırılma Senaryosu:** Genel MQTT broker'ı veya konuya abone olan üçüncü taraflar, aktif odadaki kullanıcı takma adlarını, varlık zamanlamalarını ve açık anahtarlarını doğrudan gözlemleyebilir.
- **Çözüm Talimatı:** Kullanılmayan `announce=True` yayınını kaldırın. `KEEPALIVE` mesajlarını oda anahtarıyla şifreleyin veya takma ad yerine opak/dönüşümlü oturum belirteci kullanın.

### [SEC-010] `Client._on_hello_back` Anahtar Doğrulama ve Manuel SAS Bağımlılığı
- **Seviye:** Orta
- **Konum:** `secretchat/room.py:1055-1109`
- **Sorun / Kök Neden:** `host_id_pub`, `HELLO_BACK` mesajının kendi içinde gelen anahtarla doğrulanıyor. Aktif bir ortadaki adam (MitM) saldırısı her iki tarafın `eph_pub` ve `id_pub` anahtarlarını değiştirdiğinde güvenlik tamamen kullanıcının 6 haneli SAS kodunu doğru karşılaştırmasına bağlı kalıyor.
- **İstismar veya Kırılma Senaryosu:** Kullanıcıların onay yorgunluğu (SAS fatigue) nedeniyle kodu doğrulamadan onaylaması hâlinde aktif MitM tespit edilemeyebilir.
- **Çözüm Talimatı:** Güvenlik arayüzünde SAS doğrulamasının neden zorunlu olduğunu ve onaylanmadan devam etmenin riskini daha belirgin gösterin; isteğe bağlı olarak önceki güvenilir host anahtar parmak izleri için sabitlenmiş güven (TOFU/pinning) uyarısı ekleyin.

### [SEC-011] `WS_BROKER:8084` İçin Eksik WebSocket Taşıma Ayarı
- **Seviye:** Orta
- **Konum:** `secretchat/signaling.py:34-37`, `85-95`
- **Sorun / Kök Neden:** `BROKERS` listesinde `(config.WS_BROKER, config.WS_PORT, True)` (8084 portu, TLS WebSocket) tanımlı olmasına rağmen `_make_client()` istemciyi `transport="websockets"` olmadan varsayılan TCP modunda oluşturuyor.
- **İstismar veya Kırılma Senaryosu:** Birincil TCP MQTT röleleri (8883) ağ tarafından engellendiğinde WebSocket yedeğine geçiş başarısız olur ve bağlantı kurulamaz.
- **Çözüm Talimatı:** Broker tanımına `transport` alanı ekleyin (`"tcp"` / `"websockets"`) ve `_make_client()` içinde WebSocket broker'ları için `transport="websockets"` parametresini geçirin.

### [SEC-012] Eksik `self.channel is None` Kontrolleri ve Kilit Dışı Okuma
- **Seviye:** Orta
- **Konum:** `secretchat/room.py:663`, `705`, `1112-1120`
- **Sorun / Kök Neden:** `Host._on_hello` (`663`) ve `Client.approve_sas()` (`1112-1120`), `_reject_hello` (`535`) fonksiyonunun aksine `self.channel is None` kontrolü yapmadan `publish` çağırıyor. Ayrıca `Host._on_bye` (`705`) içinde `self.member_pubs.get(nick)` kilit (`self.lock`) dışında okunuyor.
- **İstismar veya Kırılma Senaryosu:** Bağlantı kesilmesi veya kapanış sırasında gelen olaylarda `AttributeError` oluşabilir; eşzamanlı `BYE` ve üye değişikliklerinde tutarsız durum okunabilir.
- **Çözüm Talimatı:** Tüm `self.channel.publish(...)` çağrılarını yerel bir referans ve `is not None` denetimiyle koruyun. `member_pubs.get(nick)` erişimini `with self.lock:` bloğu içine alın.

### [SEC-013] `decode_image_bytes` Magic Byte Kontrolünün İşlevsiz Olması
- **Seviye:** Orta
- **Konum:** `secretchat/media.py:133-135`
- **Sorun / Kök Neden:** İzin verilen görsel imzaları `(b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF", b"BM")` kontrol edildikten sonra `pass` çalıştırılıyor; geçersiz imzalar reddedilmiyor ve tüm güvenlik yalnızca `Image.open()` ayrıştırıcısına bırakılıyor.
- **İstismar veya Kırılma Senaryosu:** Beklenmeyen/zararlı dosya formatlarının doğrudan görüntü ayrıştırıcısına ulaşma yüzeyi genişler.
- **Çözüm Talimatı:** İzin verilen magic byte ön ekleriyle eşleşmeyen verileri `ValueError` ile hemen reddedin. Ayrıca Pillow için maksimum piksel (`Image.MAX_IMAGE_PIXELS`) ve boyut sınırlarını açıkça doğrulayın.

### [SEC-014] Düz Metin Sohbet Dışa Aktarma ve `ChatStore.append` TOCTOU Yarışı
- **Seviye:** Düşük
- **Konum:** `desktop/services/chat_export.py:71-94`, `secretchat/storage.py:35-66`
- **Sorun / Kök Neden:** `chat_export.export_messages()` sohbet geçmişini şifresiz `.txt`/`.json` olarak diske yazıyor (arayüzde uyarı mevcut). Kullanılmayan `secretchat/storage.py` içindeki `ChatStore.append()` (`66`) ise `self.file_path` kontrolünü `self._lock` dışında yapıyor.
- **İstismar veya Kırılma Senaryosu:** Kullanıcı dışa aktardığı dosyayı şifresiz sakladığında yerel cihaz erişimiyle tüm geçmiş okunabilir. `ChatStore` kullanılırsa `set_recording(None)` ile yarış durumunda hata oluşabilir.
- **Çözüm Talimatı:** Dışa aktarma için isteğe bağlı parola korumalı şifreli arşiv seçeneği ekleyin. `ChatStore` tutulacaksa `self.file_path` kontrolünü ve yazma işlemini aynı `self._lock` bloğuna alın.

### [SEC-015] `honeypot.py` Disk Loglama ve Eşzamanlılık Kusurları
- **Seviye:** Düşük
- **Konum:** `secretchat/honeypot.py:69-73`, `133`, `144-156`, `195-202`
- **Sorun / Kök Neden:** Uygulama kalıcı kayıt tutmadığını belirtmesine rağmen `~/Documents/SecretChat/admin-security.log` dosyasına log yazıyor. `reset()` (`198`) fonksiyonu `_blacklist._entries` sözlüğünü `_blacklist._lock` olmadan temizliyor ve `alert(dedupe=True)` yalnızca tekil `_last_alert_key` (`133`) tutuyor.
- **İstismar veya Kırılma Senaryosu:** Beklenmedik disk izi oluşabilir, çok iş parçacıklı kullanımda `RuntimeError`/yarış durumu yaşanabilir ve ardışık iki farklı olayın tekilleştirmesi etkisiz kalabilir.
- **Çözüm Talimatı:** Disk loglamasını varsayılan olarak kapalı/opt-in hâle getirin ve UI'da şeffaf biçimde belirtin. `reset()` içinde kilit kullanın ve `_last_alert_key` yerine zaman pencereli küçük bir `dict`/`OrderedDict` kullanın.

### [SEC-016] Google Fonts Harici İstekleri (Gizlilik / IP Sızıntısı)
- **Seviye:** Düşük
- **Konum:** `desktop/windows/main_window.py`, `desktop/services/font_service.py`
- **Sorun / Kök Neden:** Kullanıcı bir Google Font seçtiğinde veya "Listeyi getir" dediğinde `fonts.google.com`, `fonts.googleapis.com` ve `fonts.gstatic.com` adreslerine doğrudan HTTPS istekleri yapılıyor.
- **İstismar veya Kırılma Senaryosu:** Gizlilik odaklı bir uygulamada üçüncü taraf sunuculara kullanıcının IP adresi ve kullanım zamanlaması iletilmiş olur.
- **Çözüm Talimatı:** Harici font yükleme özelliğini varsayılan olarak devre dışı bırakıp kullanıcı açıkça etkinleştirdiğinde veya onay kutucuğuyla bildirim göstererek çalıştırın.

### [SEC-017] Geniş `except Exception: pass` Blokları
- **Seviye:** Düşük
- **Konum:** `secretchat/signaling.py:134, 182, 196, 218, 240, 291, 360`; `secretchat/room.py:103, 112, 119, 127, 134, 184, 374, 574, 683, 712, 911`
- **Sorun / Kök Neden:** Kritik ağ ve oturum akışlarındaki istisnalar kaydedilmeden yutuluyor.
- **İstismar veya Kırılma Senaryosu:** Beklenmeyen güvenlik veya protokol hatalarının teşhis edilmesi ve izlenmesi zorlaşır.
- **Çözüm Talimatı:** Hassas anahtar/mesaj içeriği yazmadan yalnızca istisna türü ve kısa hata kodunu kaydeden sınırlı bir hata günlüğü (veya en azından spesifik istisna türlerini yakalayan bloklar) kullanın.

### [SEC-018] Python `bytes` Nesnelerinin Bellekten Sıfırlanamaması
- **Seviye:** Düşük
- **Konum:** `secretchat/room.py:187-189`, `861-863`, `1266-1273`
- **Sorun / Kök Neden:** `room_key`, `id_priv`, `eph_priv` ve `session_key` değişmez `bytes` nesneleri olarak tutulduğu için yalnızca `= None` ataması yapılıyor (arayüzde dürüstçe açıklanmış durumda).
- **İstismar veya Kırılma Senaryosu:** İşletim sistemi takas dosyası (swap) veya bellek dökümü (crash dump) durumunda anahtar parçaları bir süre bellekte kalabilir.
- **Çözüm Talimatı:** Mümkün olan oturum anahtarları için `bytearray` ve kapatma sırasında `memset`/sıfırlama yardımcıları değerlendirin; Python sınırlamalarını dokümante etmeye devam edin.

### [SEC-019] `_hkdf` İçinde Boş Salt Kullanımı
- **Seviye:** Düşük
- **Konum:** `secretchat/crypto.py:51-54`
- **Sorun / Kök Neden:** `derive_session_key`, `derive_broadcast_key` ve `derive_nonce_salt` çağrılarında `_hkdf` fonksiyonuna `b""` (boş salt) geçiriliyor.
- **İstismar veya Kırılma Senaryosu:** RFC 5869 uyarınca geçici X25519 ECDH çıktılarıyla kabul edilebilir olsa da, protokole özgü sabit veya oturum bağlamlı salt kullanmak alan ayrımını (domain separation) güçlendirir.
- **Çözüm Talimatı:** Her amaç için sabit veya oturum transcript özetinden türetilmiş açık bir `salt` değeri kullanın.

### [SEC-020] `requirements-lock.txt` Hash Doğrulaması Eksikliği
- **Seviye:** Düşük
- **Konum:** `requirements-lock.txt`
- **Sorun / Kök Neden:** Bağımlılıklar (`cryptography==50.0.2`, `PyNaCl==1.6.2`, `paho-mqtt==2.1.0`, `Pillow==12.3.0`, `PySide6_Essentials==6.12.1`) sürüme sabitlenmiş ancak `--require-hashes` bütünlük doğrulaması içermiyor.
- **İstismar veya Kırılma Senaryosu:** Paket deposu veya önbellek bütünlüğünün bozulması durumunda değiştirilmiş paketlerin yüklenmesi riski doğar.
- **Çözüm Talimatı:** Kilit dosyasını `pip-compile --generate-hashes` (veya eşdeğeri) ile SHA-256 özetlerini içerecek şekilde güncelleyin.

### [SEC-021] Kullanılmayan Modüller, Çift İmzalama ve Callback Tutarsızlığı
- **Seviye:** Düşük
- **Konum:** `secretchat/p2p.py:106-116`, `142-161`; `secretchat/stun.py:65-75`; `secretchat/room.py:838-841`, `904-912`, `977-982`
- **Sorun / Kök Neden:**
  - `secretchat/p2p.py` ve `secretchat/stun.py` masaüstü uygulaması tarafından kullanılmıyor (`transport` `"relay"` olarak sabit). Ayrıca `p2p.py` düz metin UDP yayını yapıp `from_addr` doğrulamadan paket kabul ediyor; `stun.py:_parse_xor_address` dilimleme öncesi uzunluk kontrolü yapmıyor.
  - `Client._handshake_loop` (`room.py:977-982`) `hello["sig"]` alanını art arda iki kez hesaplıyor.
  - `Host._system` (`room.py:904-912`), 4 argümanlı `_call_message` yerine 3 argümanlı `on_message("sistem", text, True)` çağırıyor.
  - `Host.send_typing` (`room.py:838-841`) istemci ve UI karşılığı olmadan bekliyor.
- **İstismar veya Kırılma Senaryosu:** Ölü/yarım kod ileride etkinleştirildiğinde kimlik doğrulamasız UDP kabulü veya `IndexError`/callback uyumsuzluğu hatalarına yol açabilir.
- **Çözüm Talimatı:** Kullanılmayan P2P/STUN/storage modüllerini temizleyin veya ayrı/güvenlik denetimli bir deneysel alana taşıyın. `room.py:977-982` arasındaki çift imzalama satırlarını teke indirin ve `Host._system` çağrısını `_call_message` ile uyumlu hâle getirin.

### [SEC-022] `dist/Schat.exe` Yeniden Derlenmemiş
- **Seviye:** Düşük
- **Konum:** `dist/Schat.exe` (derleme betikleri: `Doğrulanamadı`)
- **Sorun / Kök Neden:** Son yapılan UI ve güvenlik iyileştirmelerinden (`Qt.TextFormat.PlainText` zorlaması, oda kodu maskeleme, etkileşim düzeltmeleri) sonra çalıştırılabilir paket güncellenmemiş.
- **İstismar veya Kırılma Senaryosu:** Son kullanıcılar eski yürütülebilir dosyayı çalıştırmaya devam ederek giderilen sorunlara açık kalabilir.
- **Çözüm Talimatı:** Faz 1–2 güvenlik düzeltmeleri tamamlanıp testler geçtikten sonra `dist/Schat.exe` dosyasını temiz ortamda yeniden derleyin.

---

## 4. Aşamalı Düzeltme ve Doğrulama Listesi (Checklist)

### Faz 1 — Kritik Protokol, DoS ve Çalışma Zamanı Güvenliği
- [ ] `SEC-001`: `HELLO` imzasına `ts` alanını ekleyin ve `Host._on_hello` içinde `_ts_fresh` kontrolü yapın.
- [ ] `SEC-002`: Bekleyen el sıkışmaları `handshake_id`/parmak iziyle ayırın; aynı `nick` için mevcut kaydın üzerine yazılmasını engelleyin.
- [ ] `SEC-003`: `MEMBERS` mesajlarına artan `seq` sayacı ekleyin; `Client._on_members` içinde `_ts_fresh` ve monotonluk doğrulayın.
- [ ] `SEC-004`: `KeyedRateLimiter` içinde `clear()` yerine `OrderedDict` LRU tahliyesi uygulayın.
- [ ] `SEC-005`: İstemci `_peer_limiter` anahtarlamasını kimlik bağlaması doğrulamasından sonraya taşıyın.
- [ ] `SEC-012`: `room.py` içindeki tüm `self.channel.publish` çağrılarına `None` koruması ekleyin ve `member_pubs.get(nick)` okumasını `self.lock` içine alın.
- [ ] Doğrulama: Birim testleri (`pytest --ignore=tests/test_integration.py`) ile replay, aynı nick çakışması ve rate-limiter taşma senaryolarını test edin.

### Faz 2 — Kriptografi, Ağ ve Girdi Sertleştirme
- [ ] `SEC-006`: Oda kodu entropisini artırın (veya konu yolunda türetilmiş topic özeti kullanın).
- [ ] `SEC-007`: Kullanımdan kalkmış `derive_room_key` fonksiyonunu kaldırın veya açıkça kullanımdan düşürün.
- [ ] `SEC-008`: `ecies_decrypt` içine minimum uzunluk kontrolü ekleyin.
- [ ] `SEC-009`: Kullanılmayan `announce=True` yayınını kaldırın ve `KEEPALIVE` mesajlarından düz metin `nick` bilgisini çıkarın.
- [ ] `SEC-011`: `signaling.py` içinde `WS_BROKER:8084` için `transport="websockets"` ayarını ekleyin.
- [ ] `SEC-013`: `decode_image_bytes` içinde geçersiz magic byte verilerini `ValueError` ile reddedin ve `MAX_IMAGE_PIXELS` sınırı doğrulayın.
- [ ] `SEC-019`: `_hkdf` çağrılarında alan ayrımlı açık `salt` kullanın.
- [ ] Doğrulama: Kısa/bozuk `ecies_decrypt`, geçersiz görsel bayt dizisi ve WebSocket yapılandırma birim testlerini ekleyin.

### Faz 3 — Gizlilik, Kod Hijyeni, Tedarik Zinciri ve Dağıtım
- [ ] `SEC-010`: Arayüzde SAS doğrulama vurgusunu ve isteğe bağlı host anahtar sabitleme (TOFU) uyarısını değerlendirin.
- [ ] `SEC-014`: İsteğe bağlı şifreli sohbet dışa aktarma ekleyin; `ChatStore.append` içinde kilit kapsamını düzeltin.
- [ ] `SEC-015`: `honeypot.py` disk loglamasını varsayılan olarak kapalı yapın; `reset()` kilidi ve `dedupe` penceresini düzeltin.
- [ ] `SEC-016`: Google Fonts harici isteklerini açık kullanıcı onayına bağlayın.
- [ ] `SEC-017`: Geniş `except Exception: pass` bloklarını sınırlı hata teşhis kayıtlarıyla değiştirin.
- [ ] `SEC-018`: Anahtar sıfırlama için `bytearray` kullanım imkanını değerlendirin ve mevcut Python sınırlama notunu koruyun.
- [ ] `SEC-020`: `requirements-lock.txt` dosyasını SHA-256 hash doğrulamalı biçimde yeniden üretin.
- [ ] `SEC-021`: `p2p.py`, `stun.py` ve `storage.py` kullanım kararını netleştirin; `room.py:977-982` çift imzalamayı kaldırın; `Host._system` aritesini düzeltin.
- [ ] `SEC-022`: Tüm değişiklikler ve testler doğrulandıktan sonra `dist/Schat.exe` paketini yeniden derleyin.
- [ ] İncelenemeyen `main.py`, `build_exe.bat`, `build_exe.sh`, `Schat.spec`, `desktop/widgets/emoji_picker.py`, `desktop/services/session_controller.py:1-139`, `tools/`, `.github/` ve `requirements-dev.txt` dosyaları için ek salt-okunur tur planlayın.
