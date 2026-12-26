@echo off
rem ============================================================
rem  Schat - Schat.exe derleme scripti (Windows)
rem  Kullanim: build_exe.bat  (once requirements-dev.txt kurulu olmali)
rem ============================================================
setlocal
cd /d "%~dp0"

echo [1/3] Sabitlenmis build bagimliliklari kuruluyor...
python -m pip install -r requirements-dev.txt || goto :error

echo [2/3] Temizlik...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [3/3] Tek dosyalik exe uretiliyor...
python -m PyInstaller ^
    --name Schat ^
    --onefile ^
    --windowed ^
    --clean ^
    --noconfirm ^
    --add-data "desktop\styles;desktop\styles" ^
    --add-data "desktop\assets;desktop\assets" ^
    --icon "desktop\assets\schat.ico" ^
    main.py

if errorlevel 1 goto :error

echo [4/4] SHA-256 ve Windows ZIP paketi olusturuluyor...
python tools\package_release.py || goto :error

echo.
echo  BASARILI: dist\Schat.exe, dist\Schat.exe.sha256, dist\Schat-Windows.zip
echo  Cift tiklayarak calistirabilirsin.
goto :eof

:error
echo  HATA: Derleme basarisiz. Cikti yukarida.
exit /b 1
