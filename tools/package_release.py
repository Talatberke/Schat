"""Write release checksum sidecar and Windows distribution ZIP."""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    if sys.platform == "win32":
        binaries = [DIST / "Schat.exe"]
        archive = DIST / "Schat-Windows.zip"
    else:
        binaries = [p for p in (DIST / "Schat", DIST / "Schat.app") if p.exists()]
        archive = None

    if not binaries:
        print("HATA: dist/ içinde derlenmiş ikili bulunamadı.", file=sys.stderr)
        return 1
    for binary in binaries:
        checksum = sha256(binary)
        sidecar = binary.with_name(binary.name + ".sha256")
        sidecar.write_text(f"{checksum}  {binary.name}\n", encoding="ascii")
        print(f"{binary.name}: {binary.stat().st_size} bytes, SHA-256 {checksum}")

    if archive is not None:
        exe = binaries[0]
        sidecar = exe.with_name(exe.name + ".sha256")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
            bundle.write(exe, arcname=exe.name)
            bundle.write(sidecar, arcname=sidecar.name)
        with zipfile.ZipFile(archive, "r") as bundle:
            names = set(bundle.namelist())
            assert {exe.name, sidecar.name} == names, names
            assert hashlib.sha256(bundle.read(exe.name)).hexdigest() == sha256(exe)
        print(f"{archive.name}: {archive.stat().st_size} bytes, checksum verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
