# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path

import pytest

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
sys.path[:0] = [str(Path(__file__).resolve().parent.parent),
                str(Path(__file__).resolve().parent.parent / "dev")]

import demo
import pygame
from pilot import Pilot

from emanual import ocr
from emanual.library import Library, Progress, scan
from emanual.platforms import KNULLI
from emanual.systems import System


class Card:
    """A small user-data folder on disk."""
    systems = {"snes": System("Super Nintendo", {"sfc"}), "psx": System("PlayStation", {"chd", "m3u"})}

    def __init__(self, root: Path):
        self.root = root
        (root / "roms").mkdir(parents=True)
        self.platform = replace(KNULLI, es_systems=(), es_input=(), fullscreen=False,
                                home=str(root.parent / "config"))

    def add(self, path: str, data: str = "something") -> Path:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(data)
        return target

    def list(self, system: str, *games: str) -> Path:
        body = "".join(f"<game>{game}</game>" for game in games)
        return self.add(f"roms/{system}/gamelist.xml", f'<?xml version="1.0"?><gameList>{body}</gameList>')

    def scan(self) -> Library:
        return scan(self.platform, self.systems, str(self.root), Progress())


@pytest.fixture
def card(tmp_path):
    return Card(tmp_path / "userdata")


@pytest.fixture(scope="session", autouse=True)
def window():
    pygame.display.init()
    pygame.font.init()
    yield pygame.display.set_mode((640, 480))
    pygame.quit()


@pytest.fixture(scope="session")
def pretend(tmp_path_factory):
    """One pretend card for every test that only looks at it, with its covers already made."""
    platform = demo.build("full", str(tmp_path_factory.mktemp("demo")), extras=12)
    Pilot(platform).wait().app.close()
    return platform


@pytest.fixture(params=demo.SCREENS)
def any_screen(request):
    """Ask for this before pilot, and the test runs once for each screen we lay things out for."""
    yield pygame.display.set_mode(demo.screen(request.param))
    pygame.display.set_mode((640, 480))


@pytest.fixture
def pilot(pretend, tmp_path, monkeypatch):
    """eManuAL, open on the pretend card, with nothing remembered from other tests."""
    monkeypatch.setattr(ocr, "read", lambda *_: None)       # it starts by itself, and would slow everything down
    shutil.copytree(os.path.join(pretend.home, "covers"), tmp_path / "config" / "covers")
    pilot = Pilot(replace(pretend, home=str(tmp_path / "config"))).wait()
    yield pilot
    pilot.app.close()
