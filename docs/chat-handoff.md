# Schat sohbet aktarım notu

Bu not, Schat ile ilgili son iki sohbetten bu çalışma alanına taşınan kararları ve devam noktasını özetler.

## Ürün ve arayüz kararları

- Schat masaüstü uygulaması olarak geliştirilecek; önce Windows, sonra Linux ve macOS.
- Yeni arayüz PySide6 ile hazırlanacak. Tkinter sürümü geçiş tamamlanana kadar geri dönüş noktası olarak korunacak.
- Uygulama hesap zorunluluğu olmadan kullanılacak; ağ mimarisi P2P ve gerektiğinde relay içeren hibrit yapı olacak.
- Ürün ücretsiz ve açık kaynak kalacak; temel iletişim ve güvenlik özellikleri ücret duvarına konmayacak.
- Kalıcı kişiler, kaydedilen mesajlar ve varsayılan sohbet arşivi olmayacak. Mesajlar varsayılan olarak bellekte tutulacak.
- Sol navigasyon: Aktif oturumlar, Yeni oda oluştur, Odaya katıl, Güvenlik durumu, Bağlantı durumu, Ayarlar ve Hakkında.
- Logo gerektiğinde kullanıcıdan istenecek; o zamana kadar geçici logo kullanılmayacak.

## Devralınan durum

- Proje kaynakları ve `plan.md` bu çalışma alanında mevcut.
- Sohbetlerde önce PySide6 ortamını hazırlama, sonra çekirdek ile arayüz sınırını netleştirme kararlaştırılmış.
- Bu ortamda Python 3.14.8 var; PySide6 kurulu değil, PyNaCl kurulu görünüyor.
- `requirements-lock.txt` Python 3.12 hedefli. Önce uyumlu Python sürümü/bağımlılık ortamı çözülmeli.
- Bu klasörde `.git` deposu görünmüyor; önceki sohbetin “Git deposu ve dal hazır” notu mevcut çalışma alanıyla uyuşmuyor.
- Statik incelemede Tkinter importları `secretchat/ui.py`, `components.py` ve `emoji_picker.py` içinde. `room.py`, `crypto.py`, `messages.py`, `signaling.py`, `p2p.py`, `storage.py` tarafında doğrudan Tkinter importu görünmüyor.
- Oda katmanı `Host`/`Client` sınıflarıyla `start()`, `send_chat()`, `leave()` ve `stop()` sunuyor; `_Base` üzerinden mesaj, görsel, düzenleme/silme, katılımcı ve SAS callback'leri atanabiliyor. Ağ callback'leri arka plan iş parçacıklarından gelebileceği için PySide6 adaptörü bunları Qt signal'larına aktarmalı.
- `Client.wait_joined()` bloklayıcı bekleme yapıyor; oda açma/katılma ve bekleme çağrıları UI iş parçacığında çalıştırılmamalı.

## Sonraki adım

Python 3.12 uyumlu bir geliştirme ortamı ve PySide6 kullanılabilir hale geldikten sonra, çekirdeğin arayüzden bağımsız kalmasını koruyarak PySide6 giriş noktasını ve dar bir uygulama servisi sınırını tasarlamak. Logo, görsel kimlik uygulama aşamasına gelene kadar bekleyecek.
