# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Run eManuAL on a computer, with a pretend card, a real one, or a single PDF.

    python dev/desktop.py                      a card full of invented games
    python dev/desktop.py --scenario empty     see demo.SCENARIOS for the others
    python dev/desktop.py --size 1280x720      the shape of another screen: see demo.SCREENS
    python dev/desktop.py --root /Volumes/SHARE
    python dev/desktop.py --pdf some-manual.pdf

Poppler has to be installed: "brew install poppler", or "apt install poppler-utils".
"""

import argparse
import os
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo

from emanual import app
from emanual.library import Game, Library, Shelf
from emanual.platforms import KNULLI


def main() -> None:
    parser = argparse.ArgumentParser(description="eManuAL desktop mode")
    parser.add_argument("--scenario", choices=demo.SCENARIOS, default="full")
    parser.add_argument("--root", help="a real user-data folder, such as a mounted card")
    parser.add_argument("--pdf", help="open one PDF and nothing else")
    parser.add_argument("--size", type=demo.screen, default=(640, 480), metavar="WIDTHxHEIGHT")
    options = parser.parse_args()
    desk = replace(KNULLI, es_input=(), pad={}, fullscreen=False, home="")      # never write to a real card
    if options.pdf:
        path = os.path.abspath(options.pdf)
        game = Game(Path(path).stem, "pdf", manual=path, key=path)
        app.Worker.run = lambda worker: setattr(worker, "library", Library("", [Shelf("pdf", "This computer", [game])]))
        app.run(desk, os.path.dirname(path), size=options.size)
    elif options.root:                          # lists on the card still say /userdata, so the platform does too
        app.run(desk, os.path.abspath(options.root), size=options.size)
    else:
        app.run(demo.build(options.scenario), size=options.size)


if __name__ == "__main__":
    main()
