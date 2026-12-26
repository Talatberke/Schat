# Schat Kurulum, Güncelleme ve Kaldırma Yönergeleri

## Windows (Taşınabilir Beta Derlemesi)

### Kurulum
1. `Schat-Windows.zip` dosyasını indirin ve istediğiniz bir klasöre çıkartın.
2. İsteğe bağlı bütünlük kontrolü için PowerShell'de SHA-256 değerini doğrulayın:
   ```powershell
   Get-FileHash .\Schat.exe -Algorithm SHA256
   Get-Content .\Schat.exe.sha256
   ```
3. `Schat.exe` dosyasına çift tıklayarak çalıştırın. Python kurulumu gerekmez.

### Güncelleme
1. Açık `Schat.exe` pencerelerini kapatın.
2. Yeni `Schat-Windows.zip` arşivindeki `Schat.exe` dosyasını eskisinin üzerine kopyalayın.
3. Eski `sc/v3` istemcileri yeni `sc/v4` odalarına katılamaz; odadaki tüm katılımcılar aynı güncel sürümü kullanmalıdır.

### Kaldırma
1. `Schat.exe` uygulamasını kapatın.
2. Çıkardığınız `Schat` klasörünü (`Schat.exe`, `Schat.exe.sha256`) silin.
3. Tema tercihini de temizlemek isterseniz Windows Kayıt Defteri'ndeki `HKCU\Software\Schat\Schat` anahtarını silebilirsiniz. Sohbet geçmişi varsayılan olarak diske yazılmaz.

## Linux (Doğrulama Bekliyor)

Proje kökünde Python 3.12 sanal ortamıyla:
```bash
chmod +x build_exe.sh
./build_exe.sh
```
`build_exe.sh` `desktop/styles` ve `desktop/assets` klasörlerini pakete ekler, `tools/package_release.py` ile `dist/Schat.sha256` oluşturur. Linux'ta `--icon` PyInstaller tarafından yok sayılır; uygulama simgesi ve marka görselleri yine de paket içindedir. Farklı bir Python yorumlayıcısı kullanmak için `PYTHON=/yol/python3.12 ./build_exe.sh` çalıştırın.

Çıktı: `dist/Schat` ve `dist/Schat.sha256`. Linux masaüstü ortamında PySide6 sistem kütüphaneleri (`libxcb`, `libGL` vb.) ve çalıştırma smoke testi ayrıca doğrulanmalıdır.

## macOS (Doğrulama ve İmzalama Bekliyor)

`./build_exe.sh` macOS'ta gerçek `desktop/assets/schat.icns` simgesiyle `--windowed` derleme yapar; çıktı `dist/Schat.app` (veya `dist/Schat`) ve `dist/Schat.sha256` olur. macOS dağıtımı için ek olarak:
- `.app` paketi ve hedef mimari (`arm64` / `x86_64`) doğrulaması,
- Apple Developer sertifikasıyla kod imzalama (`codesign`) ve notarization (`notarytool`),
- Gatekeeper altında açılış testi
gerçek bir macOS ortamında yapılmalıdır.
