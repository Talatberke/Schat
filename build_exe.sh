#!/usr/bin/env bash
# ============================================================
#  SecretChat — tek dosyalık çalıştırılabilir derleme (Linux/macOS)
#  Kullanım: ./build_exe.sh
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

echo "[1/3] Sabitlenmiş build bağımlılıkları kuruluyor..."
python -m pip install -r requirements-dev.txt

echo "[2/3] Temizlik..."
rm -rf build dist

echo "[3/3] Tek dosyalık çalıştırılabilir üretiliyor..."
python -m PyInstaller \
    --name Schat \
    --onefile \
    --windowed \
    --clean \
    --noconfirm \
    --add-data "desktop/styles:desktop/styles" \
    main.py

echo
echo " BAŞARILI: dist/Schat"
