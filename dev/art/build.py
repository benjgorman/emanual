# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Bake the pixel art into the sheets eManuAL loads:  python dev/art/build.py"""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]

import pygame

import icons
import letters
import parts

ROOT = Path(__file__).resolve().parents[2]
TARGET, CHARACTER = ROOT / "emanual" / "art", ROOT / "emanual" / "character"
PRIVATE = ROOT / "private"              # the scripts that draw AL, the logo and the box art are not published
TERMS = {"copyright": "Copyright (c) 2026 Benjamin Gorman", "licence": "LicenseRef-eManuAL-AL, in LICENSE.txt beside this file"}


def main() -> None:
    TARGET.mkdir(exist_ok=True)
    pygame.image.save(parts.grid([icons.draw(name) for name in icons.NAMES]), TARGET / "icons.png")
    pygame.image.save(letters.draw(), TARGET / "letters.png")
    index = {"icons": {"size": [icons.SIZE] * 2, "columns": parts.COLUMNS, "names": list(icons.NAMES)},
             "letters": {"size": list(letters.CELL), "order": letters.ORDER}}
    (TARGET / "index.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    print(f"{len(icons.NAMES)} icons, {len(letters.ORDER)} letters")
    if not (PRIVATE / "al.py").exists():
        print("AL, the logo and the box art are left as they are")
        return
    sys.path.insert(0, str(PRIVATE))
    import al
    print(f"{parts.bake(al.animations(), CHARACTER, **TERMS)} pictures of AL")
    import box                              # it is drawn with the sheets that were just saved
    box.draw(CHARACTER, ROOT / "images")


if __name__ == "__main__":
    main()
