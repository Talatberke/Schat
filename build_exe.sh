#!/usr/bin/env bash
# ============================================================
#  Schat — tek dosyalık çalıştırılabilir derleme (Linux/macOS)
#  Kullanım: chmod +x build_exe.sh && ./build_exe.sh
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    PYTHON=python
fi

echo "[1/4] Sabitlenmiş build bağımlılıkları kuruluyor..."
"$PYTHON" -m pip install -r requirements-dev.txt

echo "[2/4] Temizlik..."
rm -rf build dist

echo "[3/4] Tek dosyalık çalıştırılabilir üretiliyor..."
ICON_ARGS=()
if [ "$(uname -s)" = "Darwin" ]; then
    ICON_ARGS=(--icon "desktop/assets/schat.icns")
fi
"$PYTHON" -m PyInstaller \
    --name Schat \
    --onefile \
    --windowed \
    --clean \
    --noconfirm \
    --add-data "desktop/styles:desktop/styles" \
    --add-data "desktop/assets:desktop/assets" \
    "${ICON_ARGS[@]}" \
    main.py

echo "[4/4] SHA-256 yan dosyası oluşturuluyor..."
"$PYTHON" tools/package_release.py

echo
if [ "$(uname -s)" = "Darwin" ]; then
    echo " BAŞARILI: dist/Schat.app (veya dist/Schat), dist/Schat.sha256"
else
    echo " BAŞARILI: dist/Schat, dist/Schat.sha256"
fi
