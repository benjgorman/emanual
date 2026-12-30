# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Everything that is specific to one firmware lives here.

To support another firmware, add a Platform and teach detect() to recognise it.
Nothing else in the code base should mention a firmware path.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Platform:
    name: str
    root: str                                    # the user-data folder
    roms: str = "roms"                           # relative to root
    es_systems: tuple[str, ...] = ()             # may use *; later files override earlier ones
    es_input: tuple[str, ...] = ()               # first match wins
    recovery: str = ""                           # what was scraped since the lists were written
    home: str = ""                               # eManuAL's own folder; empty: nothing is saved
    advice: str = ""                             # how someone gets manuals on this firmware
    pad: Mapping[str, tuple] = field(default_factory=dict)    # fallback button map
    fallback_fonts: tuple[str, ...] = ()         # for scripts the bundled font lacks
    fullscreen: bool = True


# "Anbernic RG35XX-H Controller" in KNULLI 20260511's es_input.cfg.
# Only used if that file cannot be read. Values are (type, id, value).
H700_PAD = {
    "a": ("button", 3, 1), "b": ("button", 4, 1),
    "y": ("button", 5, 1), "x": ("button", 6, 1),
    "pageup": ("button", 7, 1), "pagedown": ("button", 8, 1),
    "l2": ("button", 13, 1), "r2": ("button", 14, 1),
    "select": ("button", 9, 1), "start": ("button", 10, 1), "hotkey": ("button", 11, 1),
    "up": ("hat", 0, 1), "right": ("hat", 0, 2),
    "down": ("hat", 0, 4), "left": ("hat", 0, 8),
    "joystick1left": ("axis", 0, -1), "joystick1up": ("axis", 1, -1),
}

KNULLI = Platform(
    name="KNULLI",
    root="/userdata",
    es_systems=("/usr/share/emulationstation/es_systems.cfg",
                "/userdata/system/configs/emulationstation/es_systems.cfg",
                "/userdata/system/configs/emulationstation/es_systems_*.cfg"),
    es_input=("/userdata/system/configs/emulationstation/es_input.cfg",
              "/usr/share/emulationstation/es_input.cfg"),
    recovery="system/configs/emulationstation/recovery",
    home="/userdata/system/configs/emanual",
    advice="In KNULLI's own menu, press Start and open Scraper. Choose ScreenScraper, turn on Manual "
           "in the scraper settings, and scrape. They will be here the next time you open eManuAL.",
    pad=H700_PAD,
    fallback_fonts=("/usr/share/emulationstation/resources/DroidSansFallbackFull.ttf",),
)


def detect() -> Platform | None:
    if os.path.isdir("/usr/share/knulli"):
        return KNULLI
    return None
