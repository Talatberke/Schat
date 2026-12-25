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

`build_exe.bat` ile `dist/Schat.exe` yeniden üretildi (49,219,705 bayt). PyInstaller arşivinde `desktop\styles\dark.qss` ve `desktop\styles\light.qss` bulundu. [SHA-256 dosyası](../dist/Schat.exe.sha256): `5e3bea214bbe012db37ae3c41d03e0a0df3485d46c162cb162f1c997cd48b216`. Tam test paketi ağ testleri dahil 51 geçti (34,63 sn).

Dağıtım paketi `dist/Schat-Windows.zip` (48,899,609 bayt) exe ile checksum dosyasını içeriyor. ZIP girdileri ve checksum eşleşmesi doğrulandı.

Bu, dağıtım adımlarını ve temel akışları doğrulayan bir geliştirme derlemesidir; kod imzalama veya kurulum sihirbazı eklenmemiştir.

## Masaüstü açılış kontrolü

Son `build_exe.bat` çıktısı Windows Dosya Gezgini'nden açıldı ve ana pencere göründü. Kullanıcı oda kurma/katılma akışında sorun olmadığını bildirdi. Konsollu tanılama derlemesinde navigasyon ve tema değiştirme de kontrol edildi.

İlk dış test grubu için senaryo listesi [`docs/beta-smoke-test.md`](beta-smoke-test.md) içinde.
