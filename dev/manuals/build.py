# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Draws the pretend game manuals. Only needed after changing one: the finished PDFs are kept beside this file.

    python dev/manuals/build.py            needs Google Chrome and Poppler; CHROME says where Chrome is

Oversteer, its makers and the Novadisc 32 are all invented, and under the GPL like the rest of the code. Nothing here was
copied from a real manual. The manuals in reserved/ have a licence of their own, and what draws them is not published.
"""
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[1] / "private/manuals"
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[1]), str(PRIVATE)]

import oversteer
from kit import WORK, render


def main() -> None:
    WORK.mkdir(exist_ok=True)
    games = [(oversteer, HERE / "art")] + [(import_module(path.stem), PRIVATE) for path in sorted(PRIVATE.glob("*.py"))]
    with ThreadPoolExecutor(4) as several:
        list(several.map(lambda job: render(*job), [(art / f"{scene}.glsl", *rest) for game, art in games for scene, *rest in game.SCENES]))
        for game, _ in games:
            game.screens()
        list(several.map(lambda job: job[0].pictures(), games))
    for game, _ in games:
        game.make(HERE)
    if len(games) == 1:
        print("The manuals in reserved/ are left as they are")


if __name__ == "__main__":
    main()
