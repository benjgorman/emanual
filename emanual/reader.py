# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""The reader: pages on a full screen, and the few things that open on top of them.

A cover grows off the shelf until it is the first page. The controls show for a moment, then a page
number whenever the page changes, and all of it leaves by itself."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pygame

from . import al, pad, search
from .book import Book
from .gallery import LARGE
from .library import Game
from .prefs import HOLDS, PACES, PAPERS, Place
from .screens import Keyboard, ListScreen, Screen, Trouble, arrow, highlight
from .ui import (BLUE, BODY, BUBBLE_TEXT, DIM, INK, LINE, MIDNIGHT, MINT, PANEL, SMALL, TEXT, Canvas, count_text,
                 spin)
from .view import CLOSE, PAGE, WIDTH as FIT, View

if TYPE_CHECKING:
    from .app import App

SPEED = {"gentle": 260, "steady": 430, "quick": 720}        # pixels a second
TAP = 56                                        # pixels for one press
HOLD, RUSH = 170, 1100                          # milliseconds until it scrolls, then until it speeds up
LINGER = {"open": 3200, "zoom": 1500, "say": 3000, "page": 900, "end": 4200, "mark": 1800, "keys": 12_000}
GROW, SOON = 280, 150                           # milliseconds for a cover to come off the shelf, and to a spinner
SETTLED = 2500                                  # milliseconds of stillness before the place is saved
GLANCE = 10_000                                 # milliseconds in a manual before AL starts to read it as well
TINT = {"warm": (255, 236, 204), "dim": (176, 168, 162)}
HELD = {"level": "Level", "left": "Turned left", "right": "Turned right"}
WAYS = {pad.UP: (0, -1), pad.DOWN: (0, 1), pad.LEFT: (-1, 0), pad.RIGHT: (1, 0)}


def picture(wide: int, tall: int, pixels: Any) -> pygame.Surface:
    """Runs on a background thread, so that the page is ready to draw when it arrives."""
    image = pygame.image.frombuffer(pixels, (wide, tall), "RGB")
    return image.convert() if pygame.display.get_surface() else image.copy()


def zoom_text(zoom: float) -> str:
    return "Whole page" if zoom == PAGE else "Fit width" if zoom == FIT else f"{zoom:.0%}"


class Reader(Screen):
    """Pages are measured in the screen's own pixels, so that each is drawn at exactly the size it is shown.
    Whatever goes over them is measured like everything else."""

    def __init__(self, game: Game, app: App, shelf: pygame.Rect | None = None):
        """shelf is where the cover was standing."""
        self.game = game
        self.screen, self.zoom = app.canvas.surface.get_size(), app.canvas.zoom
        self.book = Book(game, app.prefs, picture)
        self.view: View | None = None
        self.place = app.prefs.places.get(game.key)
        self.finished = bool(self.place and self.place.finished)
        self.cover = app.gallery.get(game, LARGE)
        self.front = app.gallery.front(game)    # where the part that was on the shelf starts across it
        self.shelf, self.behind = shelf and app.canvas.spot(shelf), app.canvas.surface.copy()
        if app.prefs.hold != "level":           # the shelf stays as it was. Everything else is upright
            left, self.screen = app.prefs.hold == "left", self.screen[::-1]
            self.behind = pygame.transform.rotate(self.behind, 90 if left else -90)
            if self.shelf:
                x, y = self.shelf.center
                self.shelf.center = (y, self.behind.get_height() - x) if left else (self.behind.get_width() - y, x)
        self.close_up = CLOSE                   # the zoom that A goes back to
        self.query = ""
        self.now = 0
        self.began: int | None = None
        self.step = 0                           # of the spinner
        self.held = 0.0                         # how long a direction has been held
        self.forward = True
        self.seen = -1                          # the last picture that was noticed
        self.page = 0                           # the last page that was announced
        self.showing, self.until = "", 0        # what is over the page, and when it goes
        self.pose = "idle"
        self.said: set[str] = set()
        self.kept: tuple | None = None          # the last place saved
        self.still_since = 0
        self.opened = 0

    # Time ---------------------------------------------------------------------------------------------

    def tick(self, now: int, app: App) -> bool:
        gone, self.now = min(60, now - self.now) if self.now else 0, now
        if self.began is None:
            self.began = now
        if not self.view:
            growing = now - self.began < GROW and not app.prefs.calm
            if not growing and self._try_to_open(app):
                return True
            step, self.step = self.step, spin(now, app.prefs.calm)
            return growing or step != self.step
        if self.opened and now - self.opened >= GLANCE:         # they are staying, so have the words ready to search
            self.opened = 0
            self.book.study()
        steering = self._steer(gone, app)
        moved = self.view.settle(gone, app.prefs.calm)
        self.fetch()
        redraw = moved
        if self.book.changes != self.seen:
            self.seen, redraw = self.book.changes, True
        if self.view.page != self.page:
            self.page = self.view.page
            if not self.showing:
                self.show("page")
        if self.showing and now >= self.until:
            self.showing, redraw = "", True
        if moved or steering:
            self.still_since = now
            if self.showing in ("open", "keys"):        # reading has started, so get out of the way
                self.until = min(self.until, now + 250)
            if self.view.at_end and "finished" not in self.said and self.view.last > self.view.first:
                self.finished = True
                self.say(app, "finished", "end")
                self.keep(app, always=True)
        elif now - self.still_since > SETTLED:
            self.keep(app)
        return redraw

    def _try_to_open(self, app: App) -> bool:
        """Wait for the shape of the manual, then for the first page to be drawn."""
        if self.book.error:
            app.replace(Trouble("damaged", "This manual can't be opened",
                                f"{self.book.error}. eManuAL has not changed it. Scraping it again may help."))
            return True
        if not self.book.sizes:
            return False
        place = self.place or Place()
        view = View(self.book.sizes, place.zoom, *self.screen)
        view.place(place.page, place.down if self.place else 0.0, place.across if self.place else 0.5)
        if place.zoom > FIT:
            self.close_up = place.zoom
        if self.finished and view.at_end:       # read it already: start again from the front
            view.place(0, 0.0, 0.5)
        self.book.want(self._sorted(view), view.boxes)
        page, _, _, wide, tall = view.visible()[0]
        if not self.book.picture(page, wide, tall) and not self.book.failed(page, wide, tall) \
                and self.now - self.began < 6000:
            return False
        self.view, self.page, self.behind = view, view.page, None
        self.opened = self.still_since = self.now
        situation = "read-again" if self.finished else "welcome-back" if self.place else "first-time"
        self.say(app, situation, "open", page=str(view.page + 1))
        self.keep(app, always=True)
        return True

    def _steer(self, gone: float, app: App) -> bool:
        """Holding a direction scrolls for as long as it is held, a little faster after a while."""
        ways = [WAYS[action] for action in WAYS if action in app.held and app.stack[-1] is self]
        if not ways or self.view.zoom == PAGE:
            self.held = 0.0
            return False
        self.held += gone
        if self.held > HOLD:
            rush = 1 + 1.2 * max(0.0, min(1.0, (self.held - RUSH) / 1500))
            step = SPEED[app.prefs.pace] * rush * gone / 1000
            self._move(sum(x for x, _ in ways) * step, sum(y for _, y in ways) * step)
        return True

    def _move(self, right: float, down: float) -> None:
        if down:
            self.forward = down > 0
        self.view.nudge(right * self.zoom, down * self.zoom)

    def hold(self, app: App, step: int) -> None:
        """The handheld is held another way now, so the page is another shape."""
        app.prefs.hold = HOLDS[(HOLDS.index(app.prefs.hold) + step) % len(HOLDS)]
        app.prefs.save()
        app.orient()

    def resize(self, canvas: Canvas) -> None:
        """The screen is another shape now. Stay at the same words."""
        size = canvas.surface.get_size()
        if size != self.screen:
            self.screen, self.zoom = size, canvas.zoom
            if self.view:
                self.view.resize(*size)
            else:                               # its cover had only just left the shelf
                self.shelf, self.behind = None, pygame.transform.scale(self.behind, size)

    @staticmethod
    def _sorted(view: View) -> list[tuple[int, int, int]]:
        """Pages on screen, the most visible first."""
        def seen(item: tuple) -> int:
            _, _, top, _, tall = item
            return -(min(view.tall, top + tall) - max(0, top))
        return [(page, wide, tall) for page, _, _, wide, tall in sorted(view.visible(), key=seen)]

    def fetch(self) -> None:
        self.book.want(self._sorted(self.view), self.view.boxes, self.forward)

    def show(self, what: str) -> None:
        self.showing, self.until = what, self.now + LINGER[what]

    def say(self, app: App, situation: str, what: str, **facts: str) -> None:
        """AL appears with a line, once for each situation in each manual."""
        self._line = "" if situation in self.said else app.script.line(
            situation, lambda line: app.canvas.width(line, SMALL) <= BUBBLE_TEXT, **facts)
        self.said.add(situation)
        self.pose = al.SITTING.get(situation, "sit") if what == "open" else al.STANDING.get(situation, "idle")
        self.show(what)
        if self._line and what == "zoom":
            self.until = self.now + LINGER["say"]

    def keep(self, app: App, always: bool = False) -> None:
        """Save the place if it has moved."""
        if not self.view or not always and self.kept == (self.view.bookmark(), self.view.zoom):
            return
        self.kept = self.view.bookmark(), self.view.zoom
        (page, down, across), zoom = self.kept
        if self.view.at_end:
            page = len(self.view.boxes) - 1     # short last pages never reach the middle of the screen
        app.prefs.mark(self.game.key, Place(page, round(down, 4), round(across, 4), zoom, len(self.view.boxes),
                                            self.finished))

    def leave(self, app: App) -> None:
        self.keep(app)
        self.book.close()

    # Buttons ------------------------------------------------------------------------------------------

    def pace(self, action: str) -> int:
        if action in WAYS:
            return 300 if self.view and self.view.zoom == PAGE else 0
        return 260 if action in (pad.PAGE_UP, pad.PAGE_DOWN, pad.ZOOM_IN, pad.ZOOM_OUT) else 0

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.back()
        elif not self.view:
            return
        elif action in WAYS:
            right, down = WAYS[action]
            if self.view.zoom == PAGE:          # nothing to scroll, so turn pages instead
                self._turn(right + down)
            else:
                self._move(right * TAP, down * TAP)
        elif action in (pad.PAGE_UP, pad.PAGE_DOWN):
            self._turn(1 if action == pad.PAGE_DOWN else -1)
        elif action in (pad.ZOOM_IN, pad.ZOOM_OUT):
            if self.view.step_zoom(1 if action == pad.ZOOM_IN else -1):
                self._zoomed(app)
            else:
                self.show("zoom")
        elif action == pad.SELECT:
            self.cycle(app)
        elif action == pad.SEARCH:
            app.push(Asking(self, app))
        elif action == pad.OVERVIEW:
            app.push(Pages(self))
        elif action == pad.ARRANGE:
            app.push(Sheet(self))
        elif action == pad.START:               # and again to put them away
            self._line, self.pose, asked = "", "sit", self.showing == "keys"
            self.show("keys")
            self.until = self.now if asked else self.until

    def _turn(self, step: int) -> None:
        self.forward = step > 0
        self.view.turn(step)
        self.show("page")

    def cycle(self, app: App, step: int = 1) -> None:
        """Fit the width, then the whole page, then close up."""
        modes = [FIT, PAGE, self.close_up]
        now = modes.index(self.view.zoom) if self.view.zoom in modes else 2
        self.view.set_zoom(modes[(now + step) % 3])
        self._zoomed(app)

    def bookmark(self, app: App) -> None:
        """Put a ribbon in at this page, or take it out again."""
        if app.prefs.bookmark(self.game.key, self.view.page):
            self.say(app, "marked", "mark")
        else:
            self._line = ""
            self.show("mark")

    def _zoomed(self, app: App) -> None:
        self.still_since = self.now
        if self.view.zoom > FIT:
            self.close_up = self.view.zoom
            self.say(app, "zoomed", "zoom")
        else:
            self._line, self.pose = "", "idle"
            self.show("zoom")

    def go(self, page: int) -> None:
        self.view.go(page)
        self.show("page")

    # Drawing ------------------------------------------------------------------------------------------

    def draw(self, canvas: Canvas, app: App) -> None:
        if not self.view:
            self._draw_cover(canvas, app)
            return
        self.draw_pages(canvas, app)
        line = self._line if app.prefs.chatty else ""
        marked = self.view.page in app.prefs.bookmarks.get(self.game.key, ())
        x, foot = canvas.wide - 54, canvas.tall - 4
        if self.showing in ("open", "keys"):
            self._draw_controls(canvas, line, self.showing == "keys")
        elif self.showing == "zoom":
            left = canvas.al(self.pose, x, foot, 2)
            canvas.pill(zoom_text(self.view.zoom), left - 8, foot - 36)
            self._speak(canvas, line, left, foot - 44)
        elif self.showing == "mark":
            left = canvas.al(self.pose, x, foot, 2) if marked else canvas.wide - 2
            text = f"Page {self.view.page + 1} bookmarked" if marked else "Bookmark removed"
            canvas.pill(text, left - 8, foot - 36, "bookmark" if marked else "")
            self._speak(canvas, line, left, foot - 44)
        elif self.showing == "end":
            left = canvas.al(self.pose, x, foot, 2)
            self._speak(canvas, line, left, foot - 28)
        elif self.showing == "page":
            canvas.pill(f"{self.view.page + 1} / {len(self.view.boxes)}", canvas.wide - 10, foot - 36,
                        "bookmark" if marked else "")

    @staticmethod
    def _speak(canvas: Canvas, line: str, left: int, bottom: int) -> None:
        if line:
            wide, tall = canvas.talk + 24, canvas.speech(line)
            canvas.bubble(line, (left - 8 - wide, bottom - tall, wide, tall), "right")

    def _draw_controls(self, canvas: Canvas, line: str, every: bool) -> None:
        """The main buttons, or every one of them when somebody has asked."""
        canvas.box((0, 0, canvas.wide, 34), INK)
        canvas.box((0, 34, canvas.wide, 2), LINE)
        hints, right = [("A", "View"), ("B", "Back"), ("X", "Search"), ("Y", "Pages"),
                        ("Start", "Hide" if every else "Buttons")], canvas.wide - 14
        if every or canvas.narrow:              # there is a second line for it at the bottom
            hints.append(("Select", "View options"))
        else:
            right -= canvas.text("View options", right, 17, SMALL, TEXT, right=True) + 7
            right -= canvas.button("Select", right, 17, right=True) + 14
        if every:
            still = self.view.zoom == PAGE
            hints += [("L1 R1", "Page"), ("L2 R2", "Zoom"), ("D-pad", "Page" if still else "Scroll")]
        note = f"{zoom_text(self.view.zoom)}, {self.view.page + 1} of {len(self.view.boxes)}"
        right -= canvas.text(note, right, 17, SMALL, DIM, right=True) + 16
        canvas.text(canvas.fit(self.game.name, right - 14, BODY, True), 14, 17, BODY, TEXT, True)
        ledge = canvas.footer(hints, more=int(every))
        canvas.al(self.pose, canvas.wide - 54, ledge + 1, 2, seated=True)
        self._speak(canvas, line, canvas.wide - 96, ledge - 12)

    def _draw_cover(self, canvas: Canvas, app: App) -> None:
        """On its way from the shelf to being the first page."""
        canvas.cast = None
        surface, passed = canvas.surface, self.now - (self.began or self.now)
        share = 1.0 if app.prefs.calm else min(1.0, passed / GROW)
        share = 1 - (1 - share) ** 3            # quick off the shelf, then gently into place
        surface.blit(self.behind, (0, 0))
        dark = tuple(round(255 + (tone - 255) * share) for tone in MIDNIGHT)
        surface.fill(dark, special_flags=pygame.BLEND_RGB_MULT)
        if not self.cover:
            if passed > 400:                    # long enough to notice
                canvas.backdrop()
                canvas.footer([("B", "Back")])
                if self._situation is None:
                    self._situation, self._line = "opening", app.script.line("opening")
                canvas.standing("read", self._line if app.prefs.chatty else "")
                canvas.message(canvas.fit(self.game.name, canvas.wide - 40, BODY, True), "", 312)
                canvas.waiting("Opening", canvas.wide // 2, canvas.drop + 372, self.step)
            return
        zoom = self.place.zoom if self.place else FIT
        _, left, top, wide, tall = View([self.cover.get_size()], zoom, *self.screen).visible()[0]
        start = pygame.Rect(left, top, wide, tall)
        if self.shelf:                          # the whole page, with its front where the cover was standing
            start = pygame.Rect(self.shelf)
            start.w = round(self.shelf.w / (1 - self.front))
            start.right = self.shelf.right
        at = [round(a + (b - a) * share) for a, b in zip(start, (left, top, wide, tall))]
        folded = round(at[2] * self.front * (1 - share)) if self.shelf else 0       # and the back opens out
        area = pygame.Rect(at[0] + folded, at[1], at[2] - folded, at[3]).clip(surface.get_rect())
        if area.w and area.h:
            surface.blit(_part(self.cover, at, area, share == 1), area)
            self._tint(canvas, area, app)
        if passed > SOON or app.prefs.calm:     # it may look like a page already, but it isn't one yet
            canvas.waiting("Opening", canvas.wide // 2, canvas.tall // 2, self.step)

    @staticmethod
    def _tint(canvas: Canvas, area: pygame.Rect, app: App) -> None:
        if tint := TINT.get(app.prefs.paper):
            canvas.surface.fill(tint, area, pygame.BLEND_RGB_MULT)

    def draw_pages(self, canvas: Canvas, app: App) -> None:
        """The pages under the window, from the sharpest pictures there are so far."""
        canvas.cast = None
        surface = canvas.surface
        surface.fill(MIDNIGHT)
        for page, left, top, wide, tall in self.view.visible():
            area = pygame.Rect(left, top, wide, tall).clip(surface.get_rect())
            if not area.w or not area.h:
                continue
            exact = self.book.picture(page, wide, tall)
            image = exact or self.book.stand_in(page, wide)
            if image is None:
                self._draw_blank(canvas, page, area, self.book.failed(page, wide, tall))
                continue
            if abs(image.get_width() - wide) < 2 and abs(image.get_height() - tall) < 2:
                surface.blit(image, area, area.move(-left, -top))
            else:                               # not the right size yet: stretch the part on screen
                smooth = bool(exact) and not self.view.moving
                surface.blit(_part(image, (left, top, wide, tall), area, smooth), area)
            self._tint(canvas, area, app)

    @staticmethod
    def _draw_blank(canvas: Canvas, page: int, area: pygame.Rect, failed: bool) -> None:
        canvas.surface.fill(PANEL, area)
        pygame.draw.rect(canvas.surface, LINE, area, canvas.unit)
        x, y = area.centerx / canvas.zoom, area.centery / canvas.zoom
        if area.h > 60 * canvas.zoom:
            canvas.pixels(str(page + 1), x, y, 4, LINE, centre=True)
            if failed:
                canvas.text("This page can't be drawn", x, y + 34, SMALL, DIM, centre=True)


def _part(image: pygame.Surface, at: tuple, area: pygame.Rect, smooth: bool) -> pygame.Surface:
    """The part of a page that shows in area, when the whole page would fill at (left, top, wide, tall)."""
    left, top, wide, tall = at
    across, down = image.get_width() / wide, image.get_height() / tall
    part = pygame.Rect(int((area.x - left) * across), int((area.y - top) * down),
                       max(1, round(area.w * across)), max(1, round(area.h * down)))
    part = part.clip(image.get_rect()) if part.colliderect(image.get_rect()) else pygame.Rect(0, 0, 1, 1)
    scale = pygame.transform.smoothscale if smooth else pygame.transform.scale
    return scale(image.subsurface(part), area.size)


# Reading options -----------------------------------------------------------------------------------------

class Sheet(Screen):
    """View options. Slides over the bottom of the page, so that every change can be seen as it is made."""
    rows = ("view", "hold", "paper", "speed", "page", "mark")          # the last is one press up from the first
    ROW = 34

    def __init__(self, reader: Reader):
        self.reader = reader
        self.cursor = 0
        reader.showing = ""

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "sheet", {}

    def tick(self, now: int, app: App) -> bool:
        redraw = self.reader.tick(now, app)
        self.reader.showing = ""
        return redraw

    def pace(self, action: str) -> int:
        if action in (pad.LEFT, pad.RIGHT):
            return 110 if self.rows[self.cursor] == "page" else 0
        return super().pace(action)

    def handle(self, action: str, app: App) -> None:
        reader, row = self.reader, self.rows[self.cursor]
        if action in (pad.BACK, pad.ARRANGE):
            app.back()
        elif action == pad.SEARCH:
            app.back()
            app.push(Asking(reader, app))
        elif action == pad.START:
            app.back()
            reader.handle(action, app)
        elif action in (pad.UP, pad.DOWN):
            self.cursor = (self.cursor + (1 if action == pad.DOWN else -1)) % len(self.rows)
        elif row == "page" and action in (pad.PAGE_UP, pad.PAGE_DOWN):
            reader.go(reader.view.bound_for + (10 if action == pad.PAGE_DOWN else -10))
        elif action in (pad.LEFT, pad.RIGHT, pad.SELECT):
            step = -1 if action == pad.LEFT else 1
            if row == "mark":
                if action == pad.SELECT:
                    app.back()
                    reader.bookmark(app)
                else:
                    app.prefs.bookmark(reader.game.key, reader.view.page)
            elif row == "page":
                if action == pad.SELECT:
                    app.back()
                else:
                    reader.go(reader.view.bound_for + step)
            elif row == "view":
                reader.cycle(app, step)
            elif row == "hold":
                reader.hold(app, step)
            elif row == "paper":
                app.prefs.paper = PAPERS[(PAPERS.index(app.prefs.paper) + step) % len(PAPERS)]
                app.prefs.save()
            else:
                app.prefs.pace = PACES[(PACES.index(app.prefs.pace) + step) % len(PACES)]
                app.prefs.save()

    def draw(self, canvas: Canvas, app: App) -> None:
        reader = self.reader
        reader.draw_pages(canvas, app)
        line, _ = self.remark(app)
        bottom, wide = canvas.tall - canvas.foot, canvas.wide
        above = bottom - len(self.rows) * self.ROW - 18
        canvas.panel((6, above, wide - 12, bottom - above + 4))
        marked = reader.view.page in app.prefs.bookmarks.get(reader.game.key, ())
        action = {"page": "Read", "mark": "Take it out" if marked else "Put it in"}.get(self.rows[self.cursor], "Change")
        hints = [("A", action), ("B", "Done"), ("X", "Search")]
        if self.rows[self.cursor] == "page":
            hints.append(("L1 R1", "Ten pages"))
        canvas.footer(hints)
        for number, row in enumerate(self.rows):
            y = above + 13 + number * self.ROW
            chosen = number == self.cursor
            if chosen:
                highlight(canvas, (14, y, wide - 28, self.ROW - 2))
            icon, name, value = {
                "view": ("view", "View", zoom_text(reader.view.zoom)),
                "hold": ("turn", "Handheld", HELD[app.prefs.hold]),
                "paper": ("paper", "Paper", app.prefs.paper.title()),
                "speed": ("speed", "Scrolling", app.prefs.pace.title()),
                "page": ("file", "Go to page", f"{reader.view.bound_for + 1} of {len(reader.view.boxes)}"),
                "mark": ("bookmark", "Bookmark", "On this page" if marked else "Not on this page"),
            }[row]
            middle = y + (self.ROW - 2) // 2
            canvas.icon(icon, 26, middle - 16)
            canvas.text(name, 70, middle, BODY, TEXT, chosen)
            arrow(canvas, wide - 30, middle, 1, chosen)
            left = wide - 48 - canvas.text(value, wide - 48, middle, BODY, MINT if chosen else TEXT, chosen, right=True)
            arrow(canvas, left - 18, middle, -1, chosen)
        canvas.al("sit-read", wide - 54, above + 1, 2, seated=True)
        reader._speak(canvas, line, wide - 96, above - 10)


# Every page at once -----------------------------------------------------------------------------------------

class Pages(Screen):
    def __init__(self, reader: Reader):
        self.reader = reader
        self.cursor = self.reading = reader.view.page
        self.seen = -1

    def resize(self, canvas: Canvas) -> None:
        """As many as there is room for, and then as large as they can be."""
        wide, tall = (96, 118) if canvas.narrow else (104, 144)
        room = canvas.tall - canvas.head - canvas.foot - 10
        self.columns, self.rows = (canvas.wide - 24) // (wide + 18), room // (tall + 36)
        high = (room // self.rows - 36) // 2 * 2
        self.thumb = min(wide * high // tall, (canvas.wide - 24) // self.columns - 18), high
        self.each = self.columns * self.rows

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "pages", {}

    def tick(self, now: int, app: App) -> bool:
        self.reader.now = now                   # so that time spent here is not counted as scrolling
        seen, self.seen = self.seen, self.reader.book.changes
        return seen != self.seen

    def pace(self, action: str) -> int:
        return {pad.LEFT: 110, pad.RIGHT: 110, pad.UP: 150, pad.DOWN: 150,
                pad.PAGE_UP: 260, pad.PAGE_DOWN: 260}.get(action, 0)

    def handle(self, action: str, app: App) -> None:
        last = len(self.reader.view.boxes) - 1
        step = {pad.LEFT: -1, pad.RIGHT: 1, pad.UP: -self.columns, pad.DOWN: self.columns,
                pad.PAGE_UP: -self.each, pad.PAGE_DOWN: self.each}.get(action)
        if step:
            if 0 <= self.cursor + step <= last or abs(step) == self.each:
                self.cursor = max(0, min(last, self.cursor + step))
        elif action == pad.SELECT:
            app.back()
            self.reader.go(self.cursor)
            self.reader.view.arrive()
        elif action in (pad.BACK, pad.OVERVIEW):
            app.back()
        elif action == pad.ARRANGE:
            app.back()
            app.push(Sheet(self.reader))
        elif action == pad.SEARCH:
            app.back()
            app.push(Asking(self.reader, app))
        elif action in (pad.ZOOM_OUT, pad.ZOOM_IN):
            marks = app.prefs.bookmarks.get(self.reader.game.key, [])
            ahead = [page for page in marks if page > self.cursor] if action == pad.ZOOM_IN \
                else [page for page in reversed(marks) if page < self.cursor]
            self.cursor = ahead[0] if ahead else self.cursor

    def _size(self, page: int) -> tuple[int, int]:
        wide, tall = self.reader.view.sizes[page]
        scale = min(self.thumb[0] / wide, self.thumb[1] / tall)
        return max(1, round(wide * scale)), max(1, round(tall * scale))

    def draw(self, canvas: Canvas, app: App) -> None:
        book, count = self.reader.book, len(self.reader.view.boxes)
        first = self.cursor // self.each * self.each
        shown = range(first, min(count, first + self.each))
        after = range(shown.stop, min(count, shown.stop + self.columns))
        sharp = {page: tuple(canvas.at(side) for side in self._size(page)) for page in (*shown, *after)}
        book.want([(page, *size) for page, size in sharp.items()])
        canvas.header("Pages", canvas.fit(self.reader.game.name, min(300, canvas.wide - 220), SMALL), *self.remark(app))
        marks = app.prefs.bookmarks.get(self.reader.game.key, [])
        hints = [("A", "Read"), ("B", "Back"), ("X", "Search")]
        if marks:                               # there is only room for one of these
            hints.append(("L2 R2", "Next mark"))
        elif count > self.each:
            hints.append(("L1 R1", "More pages"))
        if canvas.narrow:                       # there is a second line
            hints.append(("Select", "View options"))
        canvas.footer(hints, f"{self.cursor + 1}/{count}")
        across, down = self.thumb[0] + 18, self.thumb[1] + 32
        edge = (canvas.wide - self.columns * across + 4) // 2 + 1
        for page in shown:
            row, column = divmod(page - first, self.columns)
            x, y = edge + column * across, canvas.head + 6 + row * (down + 4)
            middle = x + across // 2 - 2
            if page == self.cursor:
                highlight(canvas, (x, y, across - 4, down))
            wide, tall = self._size(page)
            left, top = middle - wide // 2, y + self.thumb[1] // 2 + 10 - tall // 2
            image = book.picture(page, *sharp[page]) or book.stand_in(page, sharp[page][0])
            if image:
                if image.get_size() != sharp[page]:
                    image = pygame.transform.smoothscale(image, sharp[page])
                canvas.put(image, left, top)
            else:
                canvas.box((left, top, wide, tall), PANEL)
                canvas.box((left, top, wide, tall), LINE, 2)
            if page in marks:
                canvas.ribbon(left + wide - 18, top)
            here = page == self.reading         # where the reader is
            canvas.text(f"{page + 1}, here" if here else str(page + 1), middle, y + down - 13, SMALL,
                        TEXT if here or page == self.cursor else DIM, page == self.cursor, centre=True)


# Searching the words ------------------------------------------------------------------------------------------

class Studying(Screen):
    """What the screens of a search share: AL reads any scanned pages, and results arrive as he does."""
    MUTTERS = 11_000                            # milliseconds between his remarks
    reader: Reader
    _heard: Any = None
    _next = 0

    def progress(self) -> tuple[int, int] | None:
        return self.reader.book.progress

    def tick(self, now: int, app: App) -> bool:
        book = self.reader.book
        self.reader.now = now
        muttered = False
        if not self.progress() or not self._next:
            self._next = now + self.MUTTERS
        elif now >= self._next:
            self._next, muttered = now + self.MUTTERS, True
            self.react(app, "reading")
        heard = book.heard, self.progress()
        if heard != self._heard:
            self._heard = heard
            self.hear(app)
            return True
        return muttered

    def hear(self, app: App) -> None:
        """AL has read another page."""


class Asking(Studying, Keyboard):
    """What to look for in a manual."""

    def __init__(self, reader: Reader, app: App):
        self.reader = reader
        reader.book.study()

        def done(text: str) -> None:
            reader.query = text
            app.push(Mentions(reader, text, app.canvas))
        super().__init__("Search this manual", "ask-words", self.look, done, reader.query)

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "reading" if self.progress() else self.situation, {}

    def look(self, text: str) -> tuple[str, list[tuple[str, str]]]:
        """What to say about the results so far, and the first few of them."""
        words, progress = self.reader.book.words, self.progress()
        if words is None:
            return "one moment", []
        found = search.find(words, text, 40)
        count = f"{count_text(len(words), 'page')} to search"
        if text.strip():
            count = f"on {count_text(len(found), 'page')}" if found else "" if progress else "not mentioned"
        if progress:
            count = f"{count + ', ' if found else ''}reading {progress[0]} of {progress[1]}"
        return count, [(f"Page {m.page + 1}", trimmed(m)) for m in found[:8]]

    def hear(self, app: App) -> None:
        book = self.reader.book
        self.results = self.look(self.text)
        if book.words is not None and not book.unread and not any(book.words):
            app.replace(Trouble(
                "pictures", "No words to search",
                "Every page of this manual is a picture, and no words could be made out in any of them. "
                "Press Y while reading to see all the pages at once."))


def trimmed(match: search.Match) -> str:
    return search.clip(match.before, lambda text: len(text) < 18, True) + match.found + match.after


class Mentions(Studying, ListScreen):
    """The pages that mention something, with a few of the words around it. Grows while AL is reading."""
    row_height = 60

    def __init__(self, reader: Reader, query: str, canvas: Canvas):
        super().__init__(search.find(reader.book.words or [], query), canvas)
        self.reader, self.query = reader, query

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "reading" if self.progress() else "found" if self.rows else "not-found", {}

    def hear(self, app: App) -> None:
        chosen = self.rows[self.cursor].page if self.rows else 0
        self.rows = search.find(self.reader.book.words or [], self.query)
        self.cursor = next((i for i, row in enumerate(self.rows) if row.page >= chosen), 0)
        self.move(0)

    def heading(self, app: App) -> tuple[str, str]:
        progress = self.progress()
        so_far = f", reading {progress[0]} of {progress[1]}" if progress else ""
        return f'"{self.query}"', f"on {count_text(len(self.rows), 'page')}{so_far}"

    def draw(self, canvas: Canvas, app: App) -> None:
        progress = self.progress()
        if self.rows:
            super().draw(canvas, app)
            if progress:
                canvas.progress((0, canvas.head - 2, canvas.wide, 2), progress[0] - 1, progress[1])
            return
        line = self.remark(app)[0]              # nothing yet, so AL has the room to himself
        canvas.backdrop()
        canvas.footer(self.hints(app))
        canvas.standing("study" if progress else "over", line)
        if progress:
            canvas.message(f"Reading page {progress[0]} of {progress[1]}", "Each page only has to be read once.", 306)
            canvas.progress((canvas.wide // 2 - 120, canvas.drop + 370, 240, 4), progress[0] - 1, progress[1])
        else:
            canvas.message("Not mentioned", f"{canvas.fit(self.heading(app)[0], 300)} isn't on any page AL could read.", 306)

    def hints(self, app: App) -> list[tuple[str, str]]:
        hints = [("A", "Go there"), ("B", "Back")] if self.rows else [("B", "Back")]
        return [*hints, ("L1 R1", "Page")] if len(self.rows) > self.visible else hints

    def handle(self, action: str, app: App) -> None:
        if action not in (pad.SEARCH, pad.OVERVIEW, pad.START):
            super().handle(action, app)

    def open(self, row: search.Match, app: App) -> None:
        app.back_to(self.reader)
        self.reader.view.go(row.page)
        self.reader.view.arrive()

    def draw_row(self, canvas: Canvas, app: App, row: search.Match, y: int, chosen: bool) -> None:
        canvas.text(f"Page {row.page + 1}", 28, y + 17, BODY, TEXT, True)
        canvas.text(count_text(row.count, "mention"), canvas.wide - 28, y + 17, SMALL, DIM, right=True)
        x = 28
        x += canvas.text(search.clip(row.before, lambda text: canvas.width(text, SMALL) < canvas.wide * 0.3, True),
                         x, y + 40, SMALL, DIM)
        x += canvas.text(row.found, x, y + 40, SMALL, BLUE, True)
        canvas.text(search.clip(row.after, lambda text: canvas.width(text, SMALL) < canvas.wide - 28 - x), x, y + 40,
                    SMALL, DIM)
