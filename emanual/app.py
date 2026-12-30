# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""The main loop: events in, screens out."""

from __future__ import annotations

import pygame

from . import al, pad, screens, window
from .gallery import Gallery
from .layouts import rooms
from .library import Game, Library
from .pad import Pad
from .platforms import Platform
from .prefs import Place, Prefs
from .reader import Reader
from .screens import Lost, Opening, Screen, Trouble
from .shelf import Shelf
from .sprites import Actor
from .ui import HEIGHT, WIDTH, Canvas
from .worker import Worker

KEYS = {
    pygame.K_UP: pad.UP, pygame.K_DOWN: pad.DOWN,
    pygame.K_LEFT: pad.LEFT, pygame.K_RIGHT: pad.RIGHT,
    pygame.K_PAGEUP: pad.PAGE_UP, pygame.K_PAGEDOWN: pad.PAGE_DOWN,
    pygame.K_l: pad.PAGE_UP, pygame.K_r: pad.PAGE_DOWN,
    pygame.K_MINUS: pad.ZOOM_OUT, pygame.K_EQUALS: pad.ZOOM_IN,
    pygame.K_a: pad.SELECT, pygame.K_RETURN: pad.SELECT,
    pygame.K_b: pad.BACK, pygame.K_ESCAPE: pad.BACK, pygame.K_BACKSPACE: pad.BACK,
    pygame.K_x: pad.SEARCH, pygame.K_y: pad.OVERVIEW, pygame.K_s: pad.START,
    pygame.K_TAB: pad.ARRANGE,
}
# Which way each direction points once the handheld has been turned, so that up is always up.
TURNED = {
    "left": {pad.RIGHT: pad.UP, pad.UP: pad.LEFT, pad.LEFT: pad.DOWN, pad.DOWN: pad.RIGHT},
    "right": {pad.LEFT: pad.UP, pad.UP: pad.RIGHT, pad.RIGHT: pad.DOWN, pad.DOWN: pad.LEFT},
}
REPEAT_DELAY = 400                              # milliseconds
BEDTIME = 60_000                                # with nothing to do, AL falls asleep
IDLE, BUSY = 20, 4                              # how long to rest between looks at the controls


class App:
    def __init__(self, platform: Platform, root: str | None = None, canvas: Canvas | None = None):
        self.platform = platform
        self.root = root or platform.root
        self.running = True
        self.dirty = True
        self.library: Library | None = None
        self.stack: list[Screen] = []
        self.pads: dict[int, Pad] = {}
        self.sticks: list = []                  # pygame closes a controller nobody holds
        self.held: dict[str, int] = {}          # action -> time of its next repeat
        self.now = 0
        self.touched = 0                        # when a button was last pressed
        self.asleep = False
        self.canvas = canvas or Canvas(platform.fallback_fonts)
        self.prefs = Prefs(platform.home)
        self.canvas.present = self.prefs.present
        self.gallery = Gallery(self.prefs)
        self.script = al.Script()
        self.actor = Actor(self.canvas.art.moves)
        self.actor.still = self.prefs.calm
        self.shown: tuple | None = None         # the picture of AL on screen
        self.behind: tuple | None = None        # what he is standing in front of
        self.fit(pygame.display.get_surface().get_size())
        self.scan()

    def fit(self, screen: tuple[int, int]) -> None:
        """Fill a screen of this size: the handheld's own, or a television that has just been plugged in."""
        self.canvas.resize(*screen)
        self.gallery.fit(rooms(*self.canvas.level), self.canvas.zoom)
        for open_one in self.stack:
            open_one.resize(self.canvas)

    # Navigation, called by the screens ---------------------------------------------------------------

    def scan(self) -> None:
        """Open at the shelf, with something in front of it until the manuals have arrived."""
        self.worker = Worker(self.platform, self.prefs, self.root).start()
        self.push(Shelf(self.prefs.layout))
        self.push(Opening(self.stack[0]))

    def push(self, screen: Screen) -> None:
        self.stack.append(screen)
        self.actor.once, self.dirty = "", True          # whatever AL was in the middle of, that's over
        self.orient()
        screen.resize(self.canvas)

    def replace(self, screen: Screen) -> None:
        self.stack.pop().leave(self)
        self.push(screen)

    def back(self) -> None:
        closed = self.stack.pop()
        closed.leave(self)
        self.actor.once, self.running, self.dirty = "", bool(self.stack), True
        self.orient()
        if self.stack:
            self.stack[-1].resume(closed, self)

    def orient(self) -> None:
        """Only a manual, and whatever opens on top of it, can be read with the handheld held upright."""
        way = self.prefs.hold if any(isinstance(screen, Reader) for screen in self.stack) else "level"
        way = "" if way == "level" else way
        if way != self.canvas.turned:
            self.canvas.turn(way)
            for screen in self.stack:
                screen.resize(self.canvas)
            self.held.clear()                   # a direction that is still held means another one now
            self.dirty = True

    def back_to(self, screen: Screen) -> None:
        while self.stack[-1] is not screen:
            self.back()

    def rescan(self) -> None:
        self.stack = []
        self.scan()

    def read(self, game: Game, shelf: pygame.Rect | None = None) -> None:
        """shelf is where its cover is standing, if it can be seen."""
        if game.manual:
            self.gallery.rest()
            self.push(Reader(game, self, shelf))
        else:
            self.push(Trouble("missing", f"No manual for {game.name}", self.platform.advice))

    def ask_title(self) -> None:
        self.push(screens.ask_title(self, self.stack[0]))

    # What is in the library --------------------------------------------------------------------------

    def games(self, everything: bool = False) -> list[Game]:
        return self.library.games(everything) if self.library else []

    def system_name(self, folder: str) -> str:
        return next((s.name for s in self.library.shelves if s.folder == folder), folder)

    def recent(self) -> list[tuple[Game, Place]]:
        """Opened manuals, latest first. A bookmark outlives its manual, in case the manual comes back."""
        games = self.library.by_key()
        return [(games[key], place) for key, place in self.prefs.places.items() if key in games]

    def unfinished(self) -> tuple[Game, Place] | None:
        return next((item for item in self.recent() if not item[1].finished), None)

    # Input --------------------------------------------------------------------------------------------

    def attach(self, index: int) -> None:
        stick = pygame.joystick.Joystick(index)
        name, guid = stick.get_name(), stick.get_guid()
        mapping = pad.find_mapping(self.platform.es_input, guid, name)
        print(f"controller: {name} {guid} {'mapped' if mapping else 'using fallback map'}")
        self.pads[stick.get_instance_id()] = Pad(mapping or self.platform.pad)
        self.sticks.append(stick)

    def actions(self, event: pygame.event.Event) -> list[tuple[str, bool]]:
        if event.type in (pygame.KEYDOWN, pygame.KEYUP):
            if event.key == pygame.K_F4 and event.mod & pygame.KMOD_ALT:
                self.running = False            # KNULLI's Menu+Start shortcut
                return []
            # Some launchers also turn pad buttons into key presses; don't act on both.
            if self.pads and self.platform.fullscreen:
                return []
            action = KEYS.get(event.key)
            return [(action, event.type == pygame.KEYDOWN)] if action else []
        source = self.pads.get(getattr(event, "instance_id", None))
        if source is None:
            return []
        if event.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
            return source.button(event.button, event.type == pygame.JOYBUTTONDOWN)
        if event.type == pygame.JOYHATMOTION:
            return source.hat(event.hat, *event.value)
        if event.type == pygame.JOYAXISMOTION:
            return source.axis(event.axis, event.value)
        return []

    def press(self, action: str) -> None:
        if self.stack and action != pad.MENU:
            self.stack[-1].handle(action, self)
            self.dirty = True

    def handle(self, event: pygame.event.Event, now: int) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.JOYDEVICEADDED:
            self.attach(event.device_index)
        elif event.type == pygame.JOYDEVICEREMOVED:
            self.pads.pop(event.instance_id, None)
            self.held.clear()
        elif event.type in (pygame.WINDOWEXPOSED, pygame.WINDOWSIZECHANGED):
            self.dirty = True
        for action, down in self.actions(event):
            action = TURNED.get(self.canvas.turned, {}).get(action, action)
            self.touched = now
            if not down:
                self.held.pop(action, None)
                continue
            self.held[action] = now + REPEAT_DELAY
            if {pad.START, pad.MENU} <= self.held.keys():
                self.running = False
            if self.running:
                self.press(action)

    # Loop ---------------------------------------------------------------------------------------------

    def update(self, now: int) -> None:
        for action, due in list(self.held.items()):
            if self.running and now >= due and (pace := self.stack[-1].pace(action)):
                self.held[action] = now + pace
                self.press(action)
        self.now = now
        if not self.running:
            return
        if self.stack[-1].tick(now, self):
            self.dirty = True
        if not self.library and self.worker.done:
            self._arrive()

    def _arrive(self) -> None:
        """The card has been read, or could not be."""
        self.library, self.dirty = self.worker.library, True
        if not self.library:
            if not isinstance(self.stack[-1], Lost):
                self.stack = [Lost(self.worker.error)]
        elif self.games(self.prefs.everything):
            self.stack[0].welcome(self)
        else:
            self.stack = [Trouble("empty", "No manuals yet", self.platform.advice, "Exit")]

    def draw(self, screen: pygame.Surface, now: int = 0) -> None:
        if screen.get_size() != self.canvas.screen:
            self.fit(screen.get_size())
        self.stack[-1].draw(self.canvas, self)
        self.behind = self.shown = None
        self.animate(now)
        window.show(self.canvas, screen)
        self.dirty = False

    def _mood(self, move: str, now: int) -> str:
        """The move this screen asked for, unless it is long past his bedtime."""
        sleepy = now - self.touched > BEDTIME and not move.endswith(("search", "study"))
        seat = "sit-" if move.startswith("sit") else ""
        if sleepy and not self.asleep:
            self.actor.perform(f"{seat}doze", now)
        elif self.asleep and not sleepy:
            self.actor.once = ""                # woken up, possibly halfway through nodding off
        self.asleep = sleepy
        return f"{seat}asleep" if sleepy else move

    def animate(self, now: int) -> bool:
        """Put the right picture of AL on the canvas. False if it is there already."""
        if not self.canvas.cast:
            return False
        move, x, y, scale = self.canvas.cast
        self.actor.play(self._mood(move, now), now)
        look = self.actor.look(now)
        if look == self.shown:
            return False
        surface = self.canvas.surface
        if self.behind:
            surface.blit(*self.behind)
        picture = self.canvas.art.picture("al", look[0], scale)
        area = picture.get_rect(topleft=(x, y - look[1] * scale)).clip(surface.get_rect())
        self.behind = surface.subsurface(area).copy(), area.topleft
        surface.blit(picture, (x, y - look[1] * scale))
        self.shown = look
        return True

    def close(self) -> None:
        """Bookmarks are saved here too, however eManuAL is closed."""
        self.worker.cancel()
        for screen in reversed(self.stack):
            screen.leave(self)
        self.stack = []
        self.gallery.close()


def run(platform: Platform, root: str | None = None, canvas: Canvas | None = None,
        size: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
    """size is only for a window: a handheld always uses its whole screen."""
    window.start(platform, size)
    app = App(platform, root, canvas)
    try:
        while app.running:
            now = pygame.time.get_ticks()
            for event in pygame.event.get():
                app.handle(event, now)
            app.update(now)
            drawn = False
            if app.running and app.dirty:
                app.draw(pygame.display.get_surface(), now)
                drawn = True
            elif app.running and app.animate(now):      # only AL moved
                window.show(app.canvas, pygame.display.get_surface())
            # Rest properly when nothing is moving; keep up when a page is.
            spent = pygame.time.get_ticks() - now
            pygame.time.wait(max(BUSY, 16 - spent) if drawn else IDLE)
    finally:
        app.close()
        pygame.quit()
