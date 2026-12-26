"""Generate real Windows (.ico) and macOS (.icns) app icons from the brand mark."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "desktop" / "assets"
SIZES = (16, 32, 48, 64, 128, 256)


def main() -> None:
    source = ASSETS / "app_mark.png"
    with Image.open(source) as original:
        mark = original.convert("RGBA")
        ico_sizes = [(size, size) for size in SIZES]
        mark.save(ASSETS / "schat.ico", format="ICO", sizes=ico_sizes)
        resized = [mark.resize((size, size), Image.Resampling.LANCZOS) for size in SIZES]
        resized[-1].save(
            ASSETS / "schat.icns",
            format="ICNS",
            sizes=[(size, size) for size in SIZES],
        )
    for name in ("schat.ico", "schat.icns"):
        path = ASSETS / name
        with path.open("rb") as handle:
            magic = handle.read(4)
        print(f"{name}: {path.stat().st_size} bytes, magic={magic!r}")


if __name__ == "__main__":
    main()
