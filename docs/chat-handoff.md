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
- Python 3.12.10 `.tools/python312` altına kuruldu; proje sanal ortamı `.venv` içinde.
- Kilitli çalışma zamanı paketleri, PySide6 Essentials 6.12.1 ve geliştirme/paketleme paketleri kuruldu.
- `feature/pyside6-desktop` dalı ve `3036f1a` başlangıç commit'i hazır.
- Statik incelemede Tkinter importları `secretchat/ui.py`, `components.py` ve `emoji_picker.py` içinde. `room.py`, `crypto.py`, `messages.py`, `signaling.py`, `p2p.py`, `storage.py` tarafında doğrudan Tkinter importu görünmüyor.
- Oda katmanı `Host`/`Client` sınıflarıyla `start()`, `send_chat()`, `leave()` ve `stop()` sunuyor; `_Base` üzerinden mesaj, görsel, düzenleme/silme, katılımcı ve SAS callback'leri atanabiliyor. Ağ callback'leri arka plan iş parçacıklarından gelebileceği için PySide6 adaptörü bunları Qt signal'larına aktarmalı.
- `Client.wait_joined()` bloklayıcı bekleme yapıyor; oda açma/katılma ve bekleme çağrıları UI iş parçacığında çalıştırılmamalı.
- `desktop/main.py`, `desktop/windows/main_window.py` ve `desktop/services/session_controller.py` yedi ekranlı PySide6 arayüzünü, Host/Client oda akışlarını, SAS onayını, metin mesajlarını ve kapanış temizliğini içeriyor.
- Eski Tkinter görünümüne ait kullanılmayan önizleme resimleri ve tema görüntüleme araçları kaldırıldı. Eski arayüz kaynakları, testleri ve çekirdek özellik eşlemesi tamamlanana kadar geçiş referansı olarak duruyor.

## Sonraki adım

Sıradaki adım, görsel paylaşımı, mesaj düzenleme/silme, katılımcı listesi ve gerçek bağlantı yolu bilgisini yeni sohbete bağlamak. Eski arayüz dosyaları bu özelliklerin eşlemesi tamamlanınca kaldırılabilir. Logo, görsel kimlik uygulama aşamasına gelene kadar bekleyecek.
