# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import sys

from . import __version__, platforms


def main() -> int:
    platform = platforms.detect()
    if not platform:
        print("eManuAL runs on KNULLI. On a computer, use: python dev/desktop.py", file=sys.stderr)
        return 2
    print(f"eManuAL {__version__} on {platform.name}")
    # Pygame looks for this only to find a font that eManuAL doesn't use, and works without it. On the
    # handheld it takes longer to load than all of Pygame.
    sys.modules.setdefault("pkg_resources", None)
    from . import window
    canvas = window.load(platform)
    from . import app
    app.run(platform, canvas=canvas)
    return 0


if __name__ == "__main__":
    sys.exit(main())
