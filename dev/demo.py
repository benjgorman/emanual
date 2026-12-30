# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Builds a pretend KNULLI card so eManuAL can be tried without a handheld.

Every name is invented, no file contains any game data, and the manuals are written by makepdf.py.
"""

from __future__ import annotations

import random
import shutil
import sys
import tempfile
from dataclasses import replace
from pathlib import Path
from xml.sax.saxutils import escape

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

import covers
import makepdf
import pygame

from emanual.platforms import KNULLI, Platform

MARKER = ".manual-demo"
SCENARIOS = ("full", "single", "empty", "missing")
SYSTEMS = {"snes": "sfc", "megadrive": "md", "gba": "gba", "psx": "chd", "gb": "gb", "nes": "nes", "n64": "z64",
           "gamegear": "gg"}
FIRST = ("Amber Azure Brass Cobalt Copper Crimson Crystal Ember Gilded Hollow Iron Ivory Jade Lunar Mystic Neon "
         "Obsidian Phantom Pixel Rusty Scarlet Silent Silver Solar Starlit Thunder Turbo Velvet").split()
SECOND = ("Arena Armada Bastion Brigade Caverns Circuit Citadel Corsair Drifter Dungeon Falcon Frontier Garden "
          "Harbour Knights Labyrinth Lagoon Legend Monarch Odyssey Outpost Quest Racer Raiders Saga Skies").split()

# system, name, region, kind of manual, pages, cover. The first few are made with care, for the screenshots.
STARS = [
    ("snes", "Lanterns of Saltmarsh", "(USA)", "scan", 28, "lighthouse"),
    ("snes", "The Clockwork Orchard", "(Europe)", "text", 36, "orchard"),
    ("snes", "Captain Marrow's Long Way Home", "(USA)", "spread", 24, "sea"),
    ("snes", "Mothlight", "(Japan)", "scan", 12, "mountains"),
    ("snes", "Tin Can Rally", "(USA)", "text", 14, "racer"),
    ("megadrive", "Brass Falcon", "(Europe)", "scan", 16, "burst"),
    ("megadrive", "Turbo Garden", "(USA)", "text", 16, "racer"),
    ("megadrive", "Turbo Garden", "(Japan)", "text", 12, "shapes"),
    ("gba", "Pocket Harbour", "(USA)", "text", 20, "sea"),
    ("gba", "Wandering Citadel - The Long Road to the Northern Harbour", "(Europe)", "text", 22, "castle"),
    ("psx", "Velvet Odyssey", "(USA)", "text", 96, "sunset"),
    ("psx", "Silent Frontier", "(Europe)", "scan", 18, "planet"),
    ("gb", "Mudlark!", "(World)", "scan", 8, "shapes"),
    ("snes", "Compass Cove", "(Europe)", "wrapped", 14, "sea"),
    ("gb", "Paper Express", "(USA)", "wide", 12, "racer"),
    ("nes", "Ember Quest II", "(USA)", "damaged", 1, ""),
]


def manual(path: Path, name: str, kind: str, pages: int, seed: int, system: str = "", scene: str = "") -> None:
    page = (612, 420) if kind == "wide" else covers.shape(system)
    if kind in ("text", "wide"):
        makepdf.typeset(path, name, pages, seed, page=page, scene=scene)
    elif kind == "damaged":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"%PDF-1.4\nThis download was interrupted")
    else:
        makepdf.scanned(path, name, pages, seed, round(page[1] * 2.45), kind == "spread", page, scene, kind == "wrapped")


def build(scenario: str = "full", where: str | None = None, extras: int = 40) -> Platform:
    """Create the pretend card, replacing the last one, and describe it as a platform."""
    base = Path(where or tempfile.gettempdir()) / f"manual-demo-{scenario}"
    if base.exists():
        if not (base / MARKER).exists():
            raise SystemExit(f"{base} was not made by eManuAL, so it has been left alone")
        shutil.rmtree(base)
    base.mkdir(parents=True)
    (base / MARKER).touch()
    card = base / "userdata"
    pygame.font.init()
    if scenario != "missing":
        for system in (*SYSTEMS, "tools"):
            (card / "roms" / system).mkdir(parents=True)
    rnd, lists = random.Random(86), {system: "" for system in SYSTEMS}

    def game(system: str, name: str, region: str, kind: str, pages: int, scene: str, seed: int) -> None:
        file, home = f"{name} {region}", card / "roms" / system
        (home / f"{file}.{SYSTEMS[system]}").write_bytes(b"not a game")
        entry = f"<path>./{escape(file)}.{SYSTEMS[system]}</path><name>{escape(name)}</name>"
        if kind:
            manual(home / "manuals" / f"{file}-manual.pdf", name, kind, pages, seed, system, scene)
            entry += f"<manual>./manuals/{escape(file)}-manual.pdf</manual>"
        lists[system] += f"<game>{entry}</game>\n"

    if scenario in ("full", "single"):
        stars = STARS if scenario == "full" else STARS[4:5]
        for seed, star in enumerate(stars):
            game(*star, seed)
    if scenario == "full":
        names = [f"{a} {b}" for a in FIRST for b in SECOND]
        rnd.shuffle(names)
        for seed in range(extras):
            system = rnd.choice(list(SYSTEMS))
            game(system, names.pop(), rnd.choice(("(USA)", "(Europe)", "(World)")), "text", rnd.randint(8, 32),
                 "", 100 + seed)
        for seed in range(extras // 4):         # these came without one
            game(rnd.choice(list(SYSTEMS)), names.pop(), "(USA)", "", 0, "", 200 + seed)
    if scenario != "missing":
        for system, entries in lists.items():
            if entries:
                (card / "roms" / system / "gamelist.xml").write_text(f"<gameList>\n{entries}</gameList>\n")
    return replace(KNULLI, root=str(card), es_systems=(), es_input=(), pad={}, fullscreen=False,
                   home=str(base / "config"))
