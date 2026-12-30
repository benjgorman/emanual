# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Build the zip for a GitHub release:  python dev/package.py"""

import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from emanual import __version__

PROGRAM = ROOT / "emanual/tesseract/tesseract"     # reads scanned pages; built by dev/ocr/build.sh

# Unzipped at the top of the card, everything lands in KNULLI's Tools menu.
# There must be only one .sh file: every one of them becomes a menu entry.
CONTENTS = {name: path for name, path in {
    "roms/tools/eManuAL.sh": ROOT / "eManuAL.sh",
    # For the menu: box art, a screenshot and a logo, because themes differ in which they show.
    "roms/tools/images/eManuAL-thumb.png": ROOT / "images/eManuAL-thumb.png",
    "roms/tools/images/eManuAL-image.png": ROOT / "docs/screenshots/shelf.png",
    "roms/tools/images/eManuAL-marquee.png": ROOT / "images/eManuAL-marquee.png",
    "roms/tools/eManuAL/LICENSE.txt": ROOT / "LICENSE",
    "roms/tools/eManuAL/NOTICE.txt": ROOT / "NOTICE",
    **{f"roms/tools/eManuAL/{path.relative_to(ROOT).as_posix()}": path
       for path in sorted((ROOT / "emanual").rglob("*"))
       if path.suffix in (".py", ".ttf", ".txt", ".png", ".json", ".traineddata") or path == PROGRAM},
}.items() if path.exists()}                         # a version without AL has no pictures for the menu either


def build(folder: Path = ROOT / "dist") -> Path:
    folder.mkdir(exist_ok=True)
    target = folder / f"eManuAL-{__version__}-knulli.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, source in CONTENTS.items():
            # A fixed date makes the same source always produce the same zip.
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name.endswith(".sh") or source == PROGRAM else 0o644) << 16
            archive.writestr(info, source.read_bytes())
    return target


if __name__ == "__main__":
    path = build()
    print(f"{path.relative_to(ROOT)}  {path.stat().st_size:,} bytes")
