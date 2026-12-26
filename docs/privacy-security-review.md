# Schat gizlilik ve veri yaşam döngüsü incelemesi

**Tarih:** 2026-12-25  
**Kapsam:** PySide6 oturum denetleyicisi, oda/relay kapanışı, log ve hata yolları, isteğe bağlı depolama modülü, MQTT metadata'sı ve oda anahtarı yaşam döngüsü.

## Düzeltilen bulgular

- Honeypot kalıcı günlüğüne oda kodu, rumuz ve oturum anahtarı ayrıntıları yazılabiliyordu. Günlük ve RAM alarm listesi artık yalnız zaman damgası ile sınırlı olay türü tutuyor. Geçici kara liste işlevinin gerektirdiği oturum anahtarı yalnız RAM'de kalıyor.
- Oda, mesaj, topic, rumuz ve istisna metinlerini taşıyabilen log parametreleri kaldırıldı. Hata kayıtları sabit olay açıklaması kullanıyor.
- Oturum kapanırken gönderilmemiş yazma taslağı temizlenmiyordu. Oturum kapanışında ve yeni oturum başlamadan önce temizleniyor.
- Relay dispatch kuyruğu ve callback'leri kanal kapandıktan sonra bellekte kalabiliyordu. Kapanışta worker durduruluyor, kuyruk boşaltılıyor, topic/callback referansları bırakılıyor.
- Oda kapatılırken özel imza/ECDH anahtarı ve oturuma bağlı kimlik, SAS, transcript, oda kodu ve katılımcı referansları nesneden bırakılmıyordu. Kapanış bunların referanslarını temizliyor.
- Geliştirici el sıkışma aracı oda kodu, rumuz, SAS ve test mesajlarını terminale yazabiliyordu. Çıktı artık yalnız zarf türü ve mesaj sayısı gibi test durumu bilgilerini gösteriyor.
- Gönderim, medya hazırlama, broker bağlantısı, el sıkışma ve grup anahtarı açma hatalarında ham istisna metni kullanıcı arayüzüne taşınabiliyordu. Bu metinler dosya yolu veya kütüphane iç ayrıntısı içerebileceğinden sabit hata mesajlarıyla değiştirildi. Bu incelemede uygulama tarafında crash reporter, traceback dökümü veya dosya loglayıcı yapılandırması bulunmadı.

## Doğrulama

- Honeypot testi, bilerek verilen oda/rumuz/anahtar belirteçlerinin dosya günlüğüne veya RAM alarm kaydına yazılmadığını kontrol ediyor.
- Oturum temizliği testi Host/Client özel anahtar referanslarının, oda kodunun ve Client SAS/transcript verisinin bırakıldığını kontrol ediyor.
- Relay kapanış testi bekleyen zarf kuyruğunun boşaltıldığını ve callback/topic referanslarının temizlendiğini kontrol ediyor.
- Tam test paketi: **52 geçti**.
- Varsayılan `~/Documents/SecretChat/admin-security.log` dosyası bu incelemede bulunmadı.
- `ChatStore` çağrı grafiği kontrol edildi: masaüstü ve `secretchat` çalışma akışında modül kullanılmıyor; yalnız kendi modül testleri çağırıyor. İleride bağlanırsa kayıt açıkken mesajların düz metin dosyasına yazıldığını ve `wipe()` işleminin dosyayı silmediğini ürün davranışı olarak ele almak gerekir.
- MQTT topic biçimi `sc/v4/<oda-kodu>/{data,ctrl}`. TLS bağlantısı ağdaki pasif gözlemciye karşı aktarımı korur; broker oda kodunu/topic'i, bağlantı zamanını, paket boyutlarını ve trafik sıklığını görebilir. İçerik uygulama katmanında şifreli.
- Grup anahtarı hem onaylı yeni üye katıldığında hem üye ayrıldığında yeni rastgele epoch ile yenilenip kalan/alıcı üyelere kimlik açık anahtarlarına ECIES ile sarılarak dağıtılıyor. Bu, ayrılan üyeyi sonraki epoch'lardan ve yeni üyeyi önceki epoch'lardan ayırır. Mesaj başına ratchet veya geçmiş mesajları koruyan güçlü ileri gizlilik yok: oda anahtarı sızarsa aynı epoch içindeki yakalanmış trafik açılabilir; statik alıcı kimlik özel anahtarının sonradan ele geçirilmesi, kaydedilmiş ECIES sarmallarının açılmasına imkân verebilir. Düzenli zaman tabanlı rotasyon da yok.

## Kapsam sınırları ve kalan iş

- Python `bytes`/`str` değerlerinin bellekteki eski kopyalarının fiziksel olarak üzerine yazılması garanti edilemez. Nesne referanslarını bırakmak, süreç belleği, takas dosyası veya işletim sistemi çökme dökümü için kriptografik silme garantisi değildir.
- `secretchat.storage.ChatStore` masaüstü akışında kullanılmıyor. Açıkça etkinleştirilen dosya kayıt modu mesajları düz metin dosyasına yazar; `wipe()` yalnız RAM kopyasını temizler, seçilmiş dosyayı silmez.
- Güncel masaüstü taşıması TLS'li MQTT relay kullanıyor. Broker oda topic'i, bağlantı zamanlaması ve paket boyutlarını görebilir; mesaj içeriği uygulama katmanında şifrelenir.
- Kalan ürün kararı: daha güçlü ileri gizlilik için mesaj başına/oturum ratchet tasarlamak ve kayıt dosyası özelliği gelecekte arayüze bağlanırsa açık kullanıcı kontrolü, şifreleme ve silme davranışını ayrıca tanımlamak.
