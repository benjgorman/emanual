# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Drives the real interface without a window, for the screenshots and the tests.

Time only passes when it is told to. Waiting for pages to load takes none, so results are repeatable.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from emanual import pad, window
from emanual.al import Script
from emanual.app import App
from emanual.library import Game
from emanual.platforms import Platform
from emanual.reader import Reader, Studying
from emanual.screens import Opening

FRAME = 16                                      # milliseconds
MARK = (pad.ARRANGE, pad.UP, pad.SELECT)        # puts a bookmark in a page: it is the last of the view options


class Pilot:
    def __init__(self, platform: Platform):
        pygame.display.init()
        pygame.font.init()
        self.window = pygame.display.get_surface() or pygame.display.set_mode((640, 480))
        self.now = 1000
        self.app = App(platform)
        self.app.script = Script(4)             # so that AL says the same things every time
        self.app.touched = self.now

    @property
    def top(self):
        return self.app.stack[-1]

    def frame(self) -> None:
        self.app.update(self.now)
        if self.app.running and self.app.dirty:
            self.app.draw(self.window, self.now)
        elif self.app.running:
            self.app.animate(self.now) and window.show(self.app.canvas, self.window)

    def run(self, milliseconds: int) -> Pilot:
        for _ in range(0, milliseconds, FRAME):
            self.now += FRAME
            self.frame()
        return self

    def settled(self) -> bool:
        """Nothing is being read, looked for or drawn in the background."""
        top = self.top
        app, worker = self.app, self.app.worker
        if isinstance(top, Opening):
            return False
        if isinstance(top, Studying) and (top.progress() or top.reader.book.words is None) or not worker.done or worker.library is not app.library:
            return False
        reader = getattr(top, "reader", getattr(top, "below", top))
        if isinstance(reader, Reader):
            return reader.view is not None and reader.book._pages.idle
        return app.gallery.idle

    def wait(self, until: Callable[[], bool] | None = None, limit: float = 30) -> Pilot:
        """Let the background threads finish, without any time passing on screen."""
        started, self.app.dirty = time.monotonic(), True
        self.frame()                            # drawing a screen is what asks for its pictures
        while not (until or self.settled)():
            assert time.monotonic() - started < limit, f"still waiting on {type(self.top).__name__}"
            if isinstance(self.top, Reader) and not self.top.view:
                self.now += FRAME               # a cover has to finish growing before its manual opens
            self.frame()
            time.sleep(0.002)
        self.frame()
        return self

    def press(self, *actions: str) -> Pilot:
        for action in actions:
            self.app.touched = self.now
            self.app.press(action)
            if self.app.running:
                self.frame()
        return self

    def hold(self, action: str, milliseconds: int) -> Pilot:
        """Press and keep holding, exactly as the main loop would see it."""
        self.app.held[action] = self.now + 400
        self.press(action).run(milliseconds)
        self.app.held.pop(action)
        return self

    def read(self, name: str) -> Pilot:
        self.app.read(self.game(name))
        return self.wait()

    def game(self, name: str) -> Game:
        return next(game for game in self.app.games(True) if game.name == name)

    def home(self) -> Pilot:
        while len(self.app.stack) > 1:
            self.press("back")
        return self

    def picture(self) -> pygame.Surface:
        self.app.draw(self.window, self.now)
        return self.window.copy()
