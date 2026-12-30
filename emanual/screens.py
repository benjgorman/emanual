# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""What every screen shares, and the plain ones: the keyboard, the drawer behind Start, trouble, small print.

Each screen draws itself and answers button presses; none of them read the card.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

import pygame

from . import HOME_PAGE, __author__, __version__, al, pad, search, window
from .library import Game
from .ui import (BLUE, BODY, BUBBLE_TEXT, CHOSEN, CHOSEN_LIT, DIM, INK, LINE, MARGIN, MINT, SMALL, TEXT,
                 Canvas, count_text, spin)

if TYPE_CHECKING:
    from .app import App
    from .shelf import Shelf


class Screen:
    """remark() asks what the situation is, and only finds AL a new line when that changes."""
    _situation = None
    _line = ""
    _move = ""

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "details", {}

    def remark(self, app: App) -> tuple[str, str]:
        """What AL says here, and how he sits while saying it."""
        situation, facts = self.voice(app)
        if situation != self._situation:
            self._situation = situation
            self.react(app, situation, **facts)
        return (self._line if app.prefs.chatty else ""), self._move

    def react(self, app: App, situation: str, **facts: str) -> None:
        def fits(line: str) -> bool:            # a system's name can be long
            return not facts or app.canvas.width(line, SMALL) <= BUBBLE_TEXT
        self._line = app.script.line(situation, fits, **facts)
        self._move = al.SITTING.get(situation, "sit")

    def pace(self, action: str) -> int:
        """Milliseconds between repeats while a button is held. 0: it doesn't repeat."""
        return {pad.UP: 90, pad.DOWN: 90, pad.LEFT: 90, pad.RIGHT: 90,
                pad.PAGE_UP: 180, pad.PAGE_DOWN: 180, pad.ZOOM_OUT: 180, pad.ZOOM_IN: 180}.get(action, 0)

    def tick(self, now: int, app: App) -> bool:
        """Called many times a second. Returns whether anything needs drawing again."""
        return False

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.back()

    def draw(self, canvas: Canvas, app: App) -> None:
        raise NotImplementedError

    def resize(self, canvas: Canvas) -> None:
        """It is about to be shown, or the screen is another size now that a television has been plugged in."""

    def leave(self, app: App) -> None:
        """The screen is closing for good."""

    def resume(self, closed: Screen, app: App) -> None:
        """What was on top of this screen has closed."""


class ListScreen(Screen):
    """A list with a cursor. Rows never move under it."""
    title = ""
    row_height = 52
    empty = ("Nothing here", "")
    select_label = "Open"

    def __init__(self, rows: list[Any], canvas: Canvas):
        self.rows, self.canvas = rows, canvas
        self.cursor = 0
        self.first = 0

    @property
    def top(self) -> int:
        return self.canvas.head + 8

    @property
    def visible(self) -> int:
        return (self.canvas.tall - self.canvas.foot - self.top) // self.row_height

    def handle(self, action: str, app: App) -> None:
        if action == pad.SELECT and self.rows:
            self.open(self.rows[self.cursor], app)
        elif action in (pad.UP, pad.DOWN, pad.PAGE_UP, pad.PAGE_DOWN):
            self.move({pad.UP: -1, pad.DOWN: 1, pad.PAGE_UP: -self.visible, pad.PAGE_DOWN: self.visible}[action])
        else:
            super().handle(action, app)

    def move(self, step: int) -> None:
        self.cursor = max(0, min(len(self.rows) - 1, self.cursor + step))
        if abs(step) > 1:
            self.first += step
        self.first = max(self.cursor - self.visible + 1, min(self.first, self.cursor))
        self.first = max(0, min(self.first, len(self.rows) - self.visible))

    def resize(self, canvas: Canvas) -> None:
        self.move(0)                            # keep the cursor in view

    def open(self, row: Any, app: App) -> None:
        pass

    def heading(self, app: App) -> tuple[str, str]:
        return self.title, ""

    def hints(self, app: App) -> list[tuple[str, str]]:
        return [("A", self.select_label), ("B", "Back")] if self.rows else [("B", "Back")]

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.header(*self.heading(app), *self.remark(app))
        place = f"{self.cursor + 1}/{len(self.rows)}" if len(self.rows) > self.visible else ""
        canvas.footer(self.hints(app), place)
        if not self.rows:
            canvas.message(*self.empty)
            return
        y = self.top + (self.cursor - self.first) * self.row_height
        highlight(canvas, (14, y, canvas.wide - 28, self.row_height - 3))
        for line, row in enumerate(self.rows[self.first:self.first + self.visible]):
            self.draw_row(canvas, app, row, self.top + line * self.row_height,
                          self.first + line == self.cursor)

    def draw_row(self, canvas: Canvas, app: App, row: Any, y: int, chosen: bool) -> None:
        raise NotImplementedError


def highlight(canvas: Canvas, rect: tuple[int, int, int, int]) -> None:
    """The selected item: a glowing border, a lighter panel and an arrow, plus bold text."""
    x, y, _, tall = rect
    canvas.glow(rect)
    canvas.panel(rect, CHOSEN_LIT, CHOSEN, BLUE)
    for step in range(4):
        half = 8 - step * 2
        canvas.box((x - 10 + step * 2, y + tall // 2 - half, 2, half * 2), BLUE)


# While the manuals are on their way ---------------------------------------------------------------

class Opening(Screen):
    """In front of the collection until there is something on it to look at."""
    LONGEST = 4000                              # milliseconds to wait for covers once the card has been read
    SLOW = 1500                                 # before saying what is being read

    def __init__(self, below: Screen):
        self.below = below
        self.step, self.began, self.arrived = -1, 0, 0

    def tick(self, now: int, app: App) -> bool:
        self.began = self.began or now
        if app.library:
            self.arrived = self.arrived or now
            if self.below.filled(app) or now - self.arrived > self.LONGEST:
                app.back()
                return True
        step, self.step = self.step, spin(now, app.prefs.calm)
        return step != self.step

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.running = False

    def draw(self, canvas: Canvas, app: App) -> None:
        slow = not app.library and app.now - self.began > self.SLOW
        window.opening(canvas, self.step, app.worker.progress.label if slow else "")


# When something needs saying ----------------------------------------------------------------------

class Trouble(Screen):
    """AL, a heading and an explanation."""

    def __init__(self, situation: str, title: str, body: str, label: str = "Back"):
        self.situation, self.title, self.body, self.label = situation, title, body, label

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return self.situation, {}

    def hints(self) -> list[tuple[str, str]]:
        return [("B", self.label)]

    def handle(self, action: str, app: App) -> None:
        if action in (pad.BACK, pad.SELECT):
            app.back()

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.backdrop()
        canvas.footer(self.hints())
        canvas.standing(al.STANDING.get(self.situation, "idle"), self.remark(app)[0], 262)
        canvas.message(canvas.fit(self.title, canvas.wide - 2 * MARGIN, BODY, True), self.body, 294)


class Lost(Trouble):
    """The card could not be read."""

    def __init__(self, reason: str):
        super().__init__("error", "Library not available",
                         f"{reason}. Check that the card is inserted, then try again.", "Exit")

    def hints(self) -> list[tuple[str, str]]:
        return [("Y", "Try again"), *super().hints()]

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            app.back()
        elif action in (pad.OVERVIEW, pad.SELECT):
            app.rescan()


# Search ----------------------------------------------------------------------------------------------

Preview = Callable[[str], tuple[str, list[tuple[str, str]] | list[Game]]]      # how many, and what to show


class Keyboard(Screen):
    """Letters on a grid, with results appearing while they are typed."""
    ROWS = ("1234567890", "qwertyuiop", "asdfghjkl'", "zxcvbnm-.&")
    WORDS = (("Space", 0, 4), ("Delete", 4, 3), ("Clear", 7, 3))
    LONGEST = 24

    def __init__(self, title: str, situation: str, preview: Preview, done: Callable[[str], None], text: str = ""):
        self.title, self.situation, self.preview, self.done = title, situation, preview, done
        self.text = text
        self.row, self.column = 1, 0
        self.results = preview(text)
        self.seen = -1

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return self.situation, {}

    def _word(self) -> str:
        return next(name for name, start, wide in self.WORDS if start <= self.column < start + wide)

    def progress(self) -> tuple[int, int] | None:
        """(this one, how many) while more results may still turn up."""
        return None

    def handle(self, action: str, app: App) -> None:
        if action in (pad.UP, pad.DOWN):
            self.row = (self.row + (1 if action == pad.DOWN else -1)) % 5
        elif action in (pad.LEFT, pad.RIGHT):
            step = 1 if action == pad.RIGHT else -1
            if self.row == 4:
                starts = [start for _, start, _ in self.WORDS]
                now = next(i for i, (name, _, _) in enumerate(self.WORDS) if name == self._word())
                self.column = starts[(now + step) % 3]
            else:
                self.column = (self.column + step) % 10
        elif action == pad.SELECT:
            self.type(self._word() if self.row == 4 else self.ROWS[self.row][self.column])
        elif action == pad.SEARCH:
            self.type("Delete")
        elif action == pad.OVERVIEW:
            self.type("Space")
        elif action == pad.START:
            if self.results[1] or self.text.strip() and self.progress():
                self.done(self.text.strip())
            elif self.text:
                self.react(app, "not-found")
        elif action == pad.BACK:
            app.back()

    def pace(self, action: str) -> int:
        return 130 if action == pad.SEARCH else super().pace(action)

    def type(self, key: str) -> None:
        text = {"Space": self.text + " ", "Delete": self.text[:-1], "Clear": ""}.get(key, self.text + key)
        self.text = text.lstrip()[:self.LONGEST]
        self.results = self.preview(self.text)

    def draw(self, canvas: Canvas, app: App) -> None:
        line, move = self.remark(app)
        count, found = self.results
        progress = self.progress()
        if self.text and not progress:
            move = "sit-found" if found else "sit-over"
        canvas.header(self.title, "", line, move)
        hints = [("A", "Type"), ("X", "Delete"), ("Y", "Space"), ("B", "Back")]
        canvas.footer([*hints, ("Start", "Show results")] if found or self.text.strip() and progress else hints)
        y, keys = canvas.head + 8, self._keys(canvas)
        canvas.panel((14, y, canvas.wide - 28, 38), INK, (38, 27, 70), BLUE)
        x = 28 + (canvas.text(self.text, 28, y + 18, BODY, TEXT, True) if self.text.strip() else 0)
        canvas.box((x + 2 + (6 if self.text.endswith(" ") else 0), y + 8, 2, 20), BLUE)
        canvas.text(count, canvas.wide - 28, y + 18, SMALL, DIM, right=True)
        if progress:
            canvas.progress((16, y + 35, canvas.wide - 32, 2), progress[0] - 1, progress[1])
        if found and isinstance(found[0], Game):
            self._draw_covers(canvas, app, found)
        rows = () if found and isinstance(found[0], Game) else found
        for (name, detail), y in zip(rows, range(y + 54, keys - 12, 22)):
            used = canvas.text(name, 28, y, SMALL, TEXT, True) + 14
            detail = search.clip(detail, lambda text: canvas.width(text, SMALL) <= canvas.wide - 56 - used)
            canvas.text(detail, 28 + used, y, SMALL, DIM)
        for row, letters in enumerate(self.ROWS):
            for column, key in enumerate(letters):
                self._key(canvas, column, 1, keys + row * 47, key.upper(), row == self.row and column == self.column)
        for name, start, wide in self.WORDS:
            self._key(canvas, start, wide, keys + 4 * 47, name, self.row == 4 and name == self._word())

    def tick(self, now: int, app: App) -> bool:
        seen, self.seen = self.seen, app.gallery.changes
        return seen != self.seen

    @staticmethod
    def _keys(canvas: Canvas) -> int:
        """Where the first row of keys is."""
        return canvas.tall - canvas.foot - 5 * 47 - 5

    def _draw_covers(self, canvas: Canvas, app: App, games: list[Game]) -> None:
        """What has been found so far, as it will look on the shelf."""
        app.gallery.want(games[:12])
        room = self._keys(canvas) - 134         # there is more of it on a taller screen
        high = min(room, 150)
        x, y = 28, 126 + (room - high) // 2
        for game in games[:12]:
            cover = app.gallery.get(game)
            wide, tall = cover.get_size() if cover else (3, 4)
            wide = round(wide * high / tall)
            if x + wide > canvas.wide - 28:
                break
            if cover:
                canvas.box((x - 2, y - 2, wide + 4, high + 4), INK)
                canvas.put(pygame.transform.smoothscale(cover, canvas.spot((x, y, wide, high)).size), x, y)
            else:
                canvas.panel((x, y, wide, high), CHOSEN_LIT, CHOSEN, LINE)
            x += wide + 12

    @staticmethod
    def _key(canvas: Canvas, column: int, wide: int, y: int, label: str, chosen: bool) -> None:
        each = (canvas.wide - 28) // 10
        rect = ((canvas.wide - each * 10) // 2 + column * each, y, wide * each - 4, 43)
        if chosen:
            canvas.glow(rect)
            canvas.panel(rect, (190, 226, 255), BLUE, (214, 238, 255))
        else:
            canvas.panel(rect)
        canvas.pixels(label, rect[0] + rect[2] // 2, rect[1] + 21, 2, INK if chosen else TEXT, centre=True)


def ask_title(app: App, shelf: Shelf) -> Keyboard:
    games = app.games(app.prefs.everything)

    def preview(text: str) -> tuple[str, list[Game]]:
        found = search.titles(games, text)
        return (count_text(len(found), "manual") if found else "not here") if text.strip() else "", found

    def done(text: str) -> None:
        app.back()
        shelf.show(text, search.titles(games, text), app)
    return Keyboard("Search by title", "ask-title", preview, done)


# What is behind Start -----------------------------------------------------------------------------------

class Drawer(Screen):
    """Slides over the bottom of whatever is open: a few settings, and a reminder of the buttons.
    Those keep working while it is open, so that before long nobody has to open it."""
    ROW = 36
    HINTS: list[tuple[str, str]] = []
    TOOLS: tuple = ()                           # these stay where they are on the screen underneath
    CLOSE = (pad.BACK, pad.START)
    LEAVE = (pad.SEARCH, pad.OVERVIEW)          # these open something else instead

    def __init__(self, below: Screen):
        self.below = below
        self.cursor = 0

    def rows(self, app: App) -> list[tuple[str, str, str, str, bool]]:
        """(row, icon, name, value, whether left and right change it)"""
        raise NotImplementedError

    def change(self, row: str, step: int, pressed: bool, app: App) -> None:
        raise NotImplementedError

    def tick(self, now: int, app: App) -> bool:
        return self.below.tick(now, app)

    def pace(self, action: str) -> int:
        return super().pace(action) if action in (pad.UP, pad.DOWN) else self.below.pace(action)

    def handle(self, action: str, app: App) -> None:
        rows = self.rows(app)
        if action in self.CLOSE:
            app.back()
        elif action in (pad.UP, pad.DOWN):
            self.cursor = (self.cursor + (1 if action == pad.DOWN else -1)) % len(rows)
        elif action in (pad.LEFT, pad.RIGHT, pad.SELECT):
            self.change(rows[self.cursor][0], -1 if action == pad.LEFT else 1, action == pad.SELECT, app)
        else:
            if action in self.LEAVE:
                app.back()
            self.below.handle(action, app)

    def draw(self, canvas: Canvas, app: App) -> None:
        self.below.draw(canvas, app)
        rows, (line, move) = self.rows(app), self.remark(app)
        top = canvas.tall - canvas.foot - len(rows) * self.ROW - 18
        canvas.panel((6, top, canvas.wide - 12, canvas.tall - canvas.foot - top + 4))
        canvas.footer(self.HINTS, tools=self.TOOLS)
        for number, (_, icon, name, value, turns) in enumerate(rows):
            y, chosen = top + 13 + number * self.ROW, number == self.cursor
            if chosen:
                highlight(canvas, (14, y, canvas.wide - 28, self.ROW - 1))
            middle, right = y + (self.ROW - 1) // 2, canvas.wide - 30 - (18 if turns else 0)
            canvas.icon(icon, 28, middle - 16)
            canvas.text(name, 72, middle, BODY, TEXT, chosen)
            left = right - canvas.text(value, right, middle, BODY, MINT if chosen else TEXT, chosen, right=True)
            if turns:
                arrow(canvas, canvas.wide - 30, middle, 1, chosen)
                arrow(canvas, left - 18, middle, -1, chosen)
        canvas.al(move, canvas.wide - 54, top + 1, 2, seated=True)
        if line:
            wide = canvas.width(line, SMALL) + 24
            canvas.bubble(line, (canvas.wide - 112 - wide, top - 38, wide, 28), "right")


def arrow(canvas: Canvas, x: int, y: int, way: int, chosen: bool) -> None:
    for step in range(4):
        half = 8 - step * 2
        canvas.box((x + way * step * 2 + (0 if way > 0 else 6) - 6, y - half, 2, half * 2), BLUE if chosen else LINE)


class About(Screen):
    """Wrapped, scrollable text."""
    LINE_HEIGHT = 25

    def __init__(self, app: App):
        kept = app.platform.home or "On this computer, nothing is saved."
        here = bool(app.canvas.art.moves)       # a version can be shared without him
        about = ("AL, or eManuAL in full, looks after the manuals your handheld has already downloaded. He never changes "
                 "them, and never goes online.") if here else \
            "This shows the manuals your handheld has already downloaded. It never changes them, and never goes online."
        his = [("", DIM), ("AL is not part of that. His pictures, his lines, the logo and the box art belong to Benjamin "
                           "Gorman and have a licence of their own, which comes with eManuAL. Share them freely as part "
                           "of eManuAL, and please ask before using them for anything else.", DIM)] if here else []
        self.paragraphs = [
            ("eManuAL: he's read the instructions.", MINT), (f"Version {__version__}, by {__author__}", TEXT),
            (HOME_PAGE.removeprefix("https://"), TEXT), ("", DIM),
            (about, TEXT), ("", DIM),
            ("eManuAL saves your options, your places and bookmarks, small copies of the covers and the words of "
             "manuals you have opened, in one folder of its own:", TEXT), (kept, DIM), ("", DIM),
            ("Pages are drawn by Poppler, which is part of the handheld's own software. Scanned pages are read "
             "by Tesseract, which comes with eManuAL under the Apache License 2.0. eManuAL is based on memROMry, by "
             "Benjamin Gorman: github.com/benjgorman/memromry", TEXT), ("", DIM),
            ("Copyright 2026 Benjamin Gorman and eManuAL contributors. The program is free software with no warranty. "
             "You may share it and change it under the GNU General Public License, version 3. If you do, keep "
             "this credit and share your source code.", DIM), *his]
        self.lines: list[tuple[str, tuple]] = []
        self.first = 0
        self.canvas = app.canvas

    def resize(self, canvas: Canvas) -> None:
        self.lines = [(line, colour) for text, colour in self.paragraphs
                      for line in canvas.wrap(text, canvas.wide - 2 * MARGIN - 16)]
        self.first = max(0, min(self.first, len(self.lines) - self.visible))

    @property
    def visible(self) -> int:
        return (self.canvas.tall - self.canvas.foot - self.canvas.head - 30) // self.LINE_HEIGHT

    def handle(self, action: str, app: App) -> None:
        step = {pad.UP: -1, pad.DOWN: 1, pad.PAGE_UP: -self.visible, pad.PAGE_DOWN: self.visible}.get(action)
        if step is not None:
            self.first = max(0, min(self.first + step, len(self.lines) - self.visible))
        elif action == pad.BACK:
            app.back()

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.header("About eManuAL", "", *self.remark(app))
        canvas.panel((10, canvas.head + 8, canvas.wide - 20, canvas.tall - canvas.head - canvas.foot - 16))
        last = min(len(self.lines), self.first + self.visible)
        canvas.footer([("B", "Back"), ("L1 R1", "Page")], f"{self.first + 1}-{last} of {len(self.lines)}")
        for i, (line, colour) in enumerate(self.lines[self.first:last]):
            canvas.text(line, MARGIN + 8, canvas.head + 28 + i * self.LINE_HEIGHT, BODY, colour)
