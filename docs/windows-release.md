# Windows dağıtım notları

## Geliştirme derlemesi

- Çıktı: `dist/Schat.exe` (PyInstaller one-file, pencere uygulaması)
- Arayüz: PySide6; açık ve koyu tema dosyaları exe içine eklenir.
- Taşıma: MQTT/TLS relay. P2P bu masaüstü sürümünde etkin değildir.
- Sohbet geçmişi: varsayılan olarak kalıcı değildir; oda kapandığında oturum görünümü temizlenir.
- Eski `sc/v3` istemcileri yeni `sc/v4` odalarına katılamaz. Bir odadaki herkes güncel sürümü kullanmalıdır.

## Derleme

Windows'ta Python 3.12 ve proje bağımlılıklarıyla depo kökünde çalıştırın:

```powershell
python -m pip install -r requirements-dev.txt
python -m PyInstaller --name Schat --onefile --windowed --clean --noconfirm `
  --add-data "desktop\styles;desktop\styles" main.py
```

Veya aynı komutları içeren `build_exe.bat` dosyasını çalıştırın. Dağıtılabilir dosya `dist\Schat.exe` olur. Yeniden derleme öncesinde `build` ve `dist` klasörlerinin silindiğine dikkat edin; betik bunları otomatik temizler.

## Bu çalışma ağacındaki derleme

`dist/Schat.exe` 49,220,262 bayt olarak üretildi. PyInstaller arşivinde `desktop\styles\dark.qss` ve `desktop\styles\light.qss` bulundu. Canlı Host/Client bağlantısında SAS eşleşmesi ve çift yönlü mesajlaşma kontrol edildi. `SKIP_NET=1` ile otomatik test sonucu 49 geçti, 2 ağ testi atlandı.

Bu, dağıtım adımlarını ve temel akışları doğrulayan bir geliştirme derlemesidir; kod imzalama veya kurulum sihirbazı eklenmemiştir.

## Masaüstü açılış kontrolü

`dist/Schat.exe`, Windows Dosya Gezgini'nden çift tıklanınca görünür şekilde açıldı ve ana ekran görüntülendi. Daha önce komut satırından başlatma denemeleri pencereyi görünür kılmadı; Explorer üzerinden açma bu farkı çözdü. Konsollu tanılama derlemesinde navigasyon ve tema değiştirme kontrol edildi. Gerçek tek dosyalı GUI içindeki oda akışları bu ortamda doğrulanamadı: kullanıcı onayı verilmesine rağmen masaüstü denetim aracı Schat penceresine bağlanmayı reddetti.
