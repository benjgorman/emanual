# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""The collection: every manual, cover out. This is where eManuAL opens, and the only way to a manual.

What is in it and what the buttons do is here. How it looks is in layouts.py."""

from __future__ import annotations

import random
from dataclasses import replace
from typing import TYPE_CHECKING

from . import __version__, al, pad
from .layouts import LAYOUTS, TOP, Layout
from .library import Game, initial
from .prefs import LAYOUTS as LOOKS, ORDERS, Place
from .reader import Reader
from .screens import About, Drawer, Opening, Screen
from .ui import DIM, HEIGHT, LAVENDER, LINE, MARGIN, SMALL, TEXT, WIDTH, Canvas, count_text

if TYPE_CHECKING:
    from .app import App

PAUSE, BETWEEN = 12_000, 45_000                 # looking at one cover, and the least time between remarks
RECENT = "Recently read"
ARRANGED = {"title": "A to Z", "system": "By system", "recent": "Recently read first", "newest": "Newest first"}
TOOLS = (("X", "Search"), ("Select", "View options"), ("Y", "Settings"))
SHOWN_AS = {"shelf": "Bookshelf", "list": "List", "flow": "Cover Flow"}


class Shelf(Screen):
    def __init__(self, look: str = LOOKS[0]) -> None:
        self.collections: list[tuple[str, list[Game]]] = [("", [])]     # the first is everything
        self.place = 0
        self.found: tuple[str, list[Game]] | None = None                # what a search turned up
        self.by_system = False                  # then L1 and R1 go to the next system along
        self.names: dict[str, str] = {}
        self.cursor = 0
        self.kept: Game | None = None                                   # the last one anybody chose
        self.look = look
        self.wide, self.tall = WIDTH, HEIGHT
        self.layout: Layout = LAYOUTS[look](self)
        self.now = 0
        self.seen = -1
        self.wanted: tuple | None = None
        self.line, self.move, self.until = "", "sit", 0
        self.spoke = -BETWEEN

    # What is on it ------------------------------------------------------------------------------------

    @property
    def title(self) -> str:
        if self.found:
            return f'"{self.found[0]}"'
        return self.names[self.game.system] if self.by_system and self.game else self.collections[self.place][0]

    @property
    def games(self) -> list[Game]:
        return self.found[1] if self.found else self.collections[self.place][1]

    @property
    def game(self) -> Game | None:
        return self.games[self.cursor] if self.games else None

    def stock(self, app: App) -> None:
        """Put the library on the shelf, staying at the same manual if it is still there."""
        chosen, name = self.game, self.collections[self.place][0]
        recent = [game for game, _ in app.recent()]
        everything = self._arranged(app.games(app.prefs.everything), recent, app)
        self.by_system = app.prefs.order == "system"
        self.names = {s.folder: s.name for s in app.library.shelves}
        self.collections = [("", everything)]
        if not self.by_system:                  # otherwise they are all in front of us already
            self.collections += [(RECENT, recent), *((s.name, [g for g in everything if g.system == s.folder])
                                                     for s in app.library.shelves)]
        self.collections = [c for number, c in enumerate(self.collections) if c[1] or not number]
        self.place = next((i for i, c in enumerate(self.collections) if c[0] == name), 0)
        self.wanted = None
        if self.look != app.prefs.layout:
            self.look = app.prefs.layout
            self.layout = LAYOUTS[self.look](self, self.wide, self.tall)
        self.stand_at(chosen)

    def resize(self, canvas: Canvas) -> None:
        """The shelf is always level, whichever way up a manual in front of it is."""
        if canvas.level != (self.wide, self.tall):
            self.wide, self.tall = canvas.level
            self.layout.fit(self.wide, self.tall)
            self.stand_at(self.game)
        self.wanted = None                      # even at the same size, covers may need more pixels

    @staticmethod
    def _arranged(games: list[Game], recent: list[Game], app: App) -> list[Game]:
        """games are in order of title already, and stay so wherever nothing else separates them."""
        if app.prefs.order == "system":
            systems = [shelf.folder for shelf in app.library.shelves]
            return sorted(games, key=lambda game: systems.index(game.system))
        if app.prefs.order == "recent":
            opened = set(recent)
            return recent + [game for game in games if game not in opened]
        if app.prefs.order == "newest":         # by when each manual arrived on the card
            return sorted(games, key=lambda game: -game.stamp[1])
        return games

    def stand_at(self, game: Game | None) -> None:
        """Go to a manual without the shelf rolling past, or to the start if it isn't here."""
        self.cursor = self.games.index(game) if game in self.games else 0
        self.kept = game if game in self.games else self.kept
        self.layout.fill()
        self.layout.follow()
        self.layout.settle()

    def go(self, cursor: int, first: bool = False) -> None:
        """first brings it to the top, because it is the start of something."""
        if cursor != self.cursor and 0 <= cursor < len(self.games):
            self.cursor, self.kept = cursor, self.games[cursor]
            self.layout.follow(first)

    def collection(self, step: int, app: App) -> None:
        """Round to the next or previous collection: everything, recently read, then each system.
        Arranged by system, they are all in a row already, so go there instead."""
        if self.by_system and not self.found and self.games:
            systems = [game.system for game in self.games]
            first = [place for place, system in enumerate(systems) if not place or system != systems[place - 1]]
            here = sum(place <= self.cursor for place in first) - 1
            self.go(first[(here + step) % len(first)], first=True)
        else:
            self.found, self.place = None, (self.place + step) % len(self.collections)
            self.stand_at(self.kept)
        if (self.place or self.by_system) and self.now - self.spoke > BETWEEN // 3:
            self.say(app, "recent" if self.title == RECENT else "system", system=self.title)
        else:
            self.hush()

    def show(self, query: str, games: list[Game], app: App) -> None:
        self.found = query, games
        self.stand_at(None)
        self.say(app, "found")

    def lettered(self, app: App) -> bool:
        """Whether these are in order of title, so that jumping between letters makes sense."""
        return bool(self.found) or self.title != RECENT and app.prefs.order in ("title", "system")

    def suggest(self, app: App) -> None:
        """AL picks one, preferably one nobody has opened yet."""
        others = [game for game in self.games if game.manual and game is not self.game]
        if others:
            fresh = [game for game in others if game.key not in app.prefs.places]
            self.go(self.games.index(random.choice(fresh or others)))
            self.say(app, "pick")

    def letter(self, step: int) -> None:
        """To the next letter, or back to the start of this one and then the one before."""
        letters, place = [initial(game) for game in self.games], self.cursor
        if step > 0:
            while place < len(letters) - 1 and letters[place] == letters[self.cursor]:
                place += 1
        elif place:
            place -= 1
            while place and letters[place - 1] == letters[place]:
                place -= 1
        self.go(place)

    @staticmethod
    def progress(app: App, game: Game) -> tuple[tuple[str, bool], tuple[str, bool]]:
        """What is known about a manual, and whether each is a page to go back to: how far someone has got,
        and the bookmarks they have put in it."""
        place, pages = app.prefs.places.get(game.key), app.prefs.bookmarks.get(game.key, ())
        state = "", False
        if place:
            state = (f"Page {place.page + 1} of {place.pages}", True) if place.under_way else \
                ("Read" if place.finished else "Opened", False)
        return state, (count_text(len(pages), "bookmark") if pages else "", bool(pages))

    # AL -----------------------------------------------------------------------------------------------

    def say(self, app: App, situation: str, **facts: str) -> None:
        """A remark, for as long as it takes to read. Then he goes back to minding the shelf."""
        room = self.wide - (164 + app.canvas.heading_width(self.title) if self.title else 150)      # as in _draw_top
        line = app.script.line(situation, lambda text: app.canvas.width(text, SMALL) <= room, **facts)
        self.line = line if app.prefs.chatty and app.canvas.present else ""
        self.move = al.SITTING.get(situation, "sit")
        self.spoke, self.until = self.now, self.now + 2200 + 55 * len(line)
        if situation in ("first", "returned"):
            app.actor.perform("sit-hop", self.now)

    def hush(self) -> None:
        self.line, self.move, self.until = "", "sit", 0

    def welcome(self, app: App) -> None:
        """The library has just arrived."""
        current = app.unfinished()
        self.stock(app)
        if current:
            self.stand_at(current[0])
        new = not any(app.prefs.has_cover(game.key, game.stamp) for game in self.games[:4])
        self.say(app, "resume" if current else "dusting" if new and app.prefs.folder else "welcome")

    def filled(self, app: App) -> bool:
        """Whether every cover that can be seen is here."""
        self._ask_for_covers(app)
        near = [self.games[place] for place in self.layout.near()[:self.layout.shown] if place < len(self.games)]
        return all(app.gallery.ready(game, self.layout.size) for game in near)

    def resume(self, closed: Screen, app: App) -> None:
        self.wanted, self.now = None, app.now
        if isinstance(closed, Opening) and self.until:  # nobody could see him say it until now
            self.until, self.spoke = app.now + self.until - self.spoke, app.now
        if not isinstance(closed, Reader):
            return
        self.stock(app)
        if not closed.view:
            return
        if closed.finished and not (closed.place and closed.place.finished):
            self.say(app, "returned")
        elif not closed.place:
            self.say(app, "first")
        elif self.now - self.spoke > BETWEEN:
            self.say(app, "again" if closed.finished else "kept", page=str(closed.view.page + 1))

    # Time and buttons ---------------------------------------------------------------------------------

    def tick(self, now: int, app: App) -> bool:
        gone, self.now = min(60, now - self.now) if self.now else 0, now
        moved = self.layout.tick(gone, app.prefs.calm)
        if self.until and now >= self.until:
            self.hush()
            moved = True
        if self.games and now - app.touched > PAUSE and self.spoke < app.touched and now - self.spoke > BETWEEN:
            self.say(app, "admire")
            moved = True
        seen, self.seen = self.seen, app.gallery.changes
        return moved or seen != self.seen

    def pace(self, action: str) -> int:
        return {pad.PAGE_UP: 340, pad.PAGE_DOWN: 340, pad.ZOOM_OUT: 240, pad.ZOOM_IN: 240,
                **self.layout.paces}.get(action, 0)

    def handle(self, action: str, app: App) -> None:
        if action == pad.BACK:
            if self.found or self.place:        # back to the whole collection first
                self.found, self.place = None, 0
                self.stand_at(self.kept)
                self.hush()
            else:
                app.back()
        elif action in (pad.OVERVIEW, pad.START):
            app.push(Cupboard(self))
        elif action == pad.ARRANGE:
            app.push(Arranging(self))
        elif not self.games:
            return
        elif action in (pad.LEFT, pad.RIGHT, pad.UP, pad.DOWN):
            self.go(self.layout.step(action))
        elif action in (pad.PAGE_UP, pad.PAGE_DOWN):
            self.collection(1 if action == pad.PAGE_DOWN else -1, app)
        elif action in (pad.ZOOM_OUT, pad.ZOOM_IN):
            step = 1 if action == pad.ZOOM_IN else -1
            if self.lettered(app):
                self.letter(step)
            else:
                self.go(self.layout.far(step))
        elif action == pad.SEARCH:
            app.ask_title()
        elif action == pad.SELECT:
            self.hush()
            self.kept = self.game
            app.read(self.game, self.layout.rect(self.cursor, app))

    # Drawing ------------------------------------------------------------------------------------------

    def _ask_for_covers(self, app: App) -> None:
        """What is in front of us, then what is on either side, then everything else."""
        near = [place for place in self.layout.near() if place < len(self.games)]
        wanted = near, self.cursor, self.place, self.found, len(self.games)
        if wanted != self.wanted:
            self.wanted = wanted
            app.gallery.want([self.games[place] for place in near], self.game, app.games(), self.layout.size)

    def draw(self, canvas: Canvas, app: App) -> None:
        self._ask_for_covers(app)
        if self.look == LOOKS[0]:
            canvas.wall()
        else:
            canvas.backdrop(quiet=self.look == "list")
        canvas.clip((0, TOP, self.wide, self.layout.bottom - TOP - self.layout.spare))
        if self.games or self.look == LOOKS[0]:         # an empty bookcase is still a bookcase
            self.layout.draw(canvas, app)
        canvas.clip()
        self._draw_top(canvas)
        self._draw_label(canvas, app)
        leave = "Back" if self.found or self.place else "Exit"
        if self.games:
            canvas.footer([("A", "Open"), ("B", leave)], tools=TOOLS)
        else:
            canvas.footer([("B", leave)])

    def _draw_top(self, canvas: Canvas) -> None:
        """The top of the bookcase, with the name of the collection, and AL sitting on it."""
        canvas.box((0, TOP - 6, self.wide, 2), LAVENDER)
        canvas.box((0, TOP - 4, self.wide, 4), LINE)
        room = self.wide - 100 if canvas.present else self.wide - MARGIN
        if canvas.present:
            canvas.halo(self.wide - 46, 30, 150, 96)
        if self.line:
            wide = canvas.width(self.line, SMALL) + 24
            canvas.bubble(self.line, (room - 8 - wide, 14, wide, 28), "right")
            room -= wide + 20
        if self.title:
            canvas.heading(self.title, MARGIN, 28, room - MARGIN)
        elif room >= 180:                       # or he is in the middle of a long sentence
            canvas.name(MARGIN, 28)
        canvas.al(self.move, self.wide - 46, TOP - 6, 2, seated=True)

    def _draw_label(self, canvas: Canvas, app: App) -> None:
        """Like the card beside a picture: what it is, and what it was for. The shoulder buttons are on
        either side of it: one pair changes what is on show, the other moves along it."""
        middle, high, low = self.wide // 2, self.layout.bottom + 8, self.layout.bottom + 25
        if self.games:
            line = (high + low) // 2
            words = "Change", "system" if self.by_system and not self.found else "shelf"
            left = 14 + canvas.button("L1 R1", 14, line) + 7
            canvas.text(words[0], left, high, SMALL, TEXT), canvas.text(words[1], left, low, SMALL, TEXT)
            words = ("Next", "letter") if self.lettered(app) else ("Skip", "a few")
            left = self.wide - 14 - max(canvas.width(word, SMALL) for word in words)
            canvas.text(words[0], left, high, SMALL, TEXT), canvas.text(words[1], left, low, SMALL, TEXT)
            canvas.button("L2 R2", left - 7, line, right=True)
        if self.look == "list" and self.game:   # its name is in the list already
            canvas.text("Order", middle, high, SMALL, DIM, centre=True)
            canvas.text(ARRANGED[app.prefs.order], middle, low, SMALL, TEXT, centre=True)
        elif self.game:
            canvas.heading(self.game.name, middle, high, self.wide - 312, centre=True)
            self._draw_details(canvas, app, middle, low)

    def _draw_details(self, canvas: Canvas, app: App, middle: int, y: int) -> None:
        """The system, then what the ribbon is for: the page A goes back to, or else the bookmarks."""
        note = next((text.partition(" of ")[0] for text, ribbon in self.progress(app, self.game) if ribbon), "")
        beside = canvas.width(note, SMALL) + 34 if note else 0
        system = canvas.fit(app.system_name(self.game.system), self.wide - 312 - beside, SMALL)
        x = middle - (canvas.width(system, SMALL) + beside) // 2
        x += canvas.text(system, x, y, SMALL, DIM)
        if note:
            canvas.icon("bookmark", x + 14, y - 8, 1)
            canvas.text(note, x + 34, y, SMALL, TEXT)


# The drawers -----------------------------------------------------------------------------------------------

class Pull(Drawer):
    """What the drawers here share. Search, View options and Settings stay where they are underneath."""
    HINTS = [("A", "Change"), ("B", "Done")]
    TOOLS = TOOLS

    def draw(self, canvas: Canvas, app: App) -> None:
        self.below.hush()                       # there is only one of him
        super().draw(canvas, app)


class Arranging(Pull):
    """View options: how the collection looks. It changes behind the drawer, as each choice is made."""
    CLOSE = (pad.BACK, pad.ARRANGE)
    LEAVE = (pad.SEARCH, pad.OVERVIEW, pad.START)

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "arranging", {}

    def rows(self, app: App) -> list[tuple[str, str, str, str, bool]]:
        prefs = app.prefs
        return [("layout", "layout", "Layout", SHOWN_AS[prefs.layout], True),
                ("order", "shelf", "Order", ARRANGED[prefs.order], True),
                ("ribbons", "bookmark", "Ribbons on covers", "Shown" if prefs.ribbons else "Hidden", True),
                ("everything", "missing", "Games without manuals", "Shown" if prefs.everything else "Hidden", True),
                ("choose", "dice", "Let AL choose one" if app.canvas.present else "Choose one for me", "", False)]

    def change(self, row: str, step: int, pressed: bool, app: App) -> None:
        prefs, shelf = app.prefs, self.below
        if row == "choose":
            if pressed:
                app.back()
                shelf.suggest(app)
            return
        if row == "layout":
            prefs.layout = LOOKS[(LOOKS.index(prefs.layout) + step) % len(LOOKS)]
        elif row == "order":
            prefs.order = ORDERS[(ORDERS.index(prefs.order) + step) % len(ORDERS)]
            shelf.found = None
        elif row == "ribbons":
            prefs.ribbons = not prefs.ribbons
        else:
            prefs.everything = not prefs.everything
        prefs.save()
        shelf.stock(app)
        if row == "order" and prefs.order in ("recent", "newest"):
            shelf.stand_at(None)                # the ones it is about are at the front


class Cupboard(Pull):
    """Settings: everything that isn't a manual, out of sight until someone asks for it."""
    CLOSE = (pad.BACK, pad.OVERVIEW, pad.START)
    LEAVE = (pad.SEARCH, pad.ARRANGE)

    def __init__(self, shelf: Shelf):
        super().__init__(shelf)
        self.sure = False
        self.before: dict[str, Place] | None = None     # so that changing "This manual" can be undone

    def voice(self, app: App) -> tuple[str, dict[str, str]]:
        return "options", {}

    def rows(self, app: App) -> list[tuple[str, str, str, str, bool]]:
        prefs, count, game = app.prefs, len(app.prefs.places), self.below.game
        forget = "Press A again" if self.sure else count_text(count, "manual") if count else "Nothing yet"
        rows = []
        if game and game.manual:
            rows.append(("read", "manual", "This manual", self._state(prefs.places.get(game.key)), True))
        rows.append(("motion", "motion", "Animation", "Reduced" if prefs.calm else "Full", True))
        if app.canvas.art.moves:                # a version can be shared without him
            rows.append(("present", "glasses", "AL", "Shown" if prefs.present else "Hidden", True))
        if app.canvas.present:
            rows.append(("comments", "speech", "AL's comments", "On" if prefs.chatty else "Off", True))
        return [*rows, ("forget", "recent", "Forget what I've read", forget, False),
                ("about", "file", "About eManuAL", __version__ if prefs.saved else "Can't save settings", False)]

    @staticmethod
    def _state(place: Place | None) -> str:
        return "Unread" if not place else "Part read" if place.under_way else "Read"

    def handle(self, action: str, app: App) -> None:
        if action != pad.SELECT:
            self.sure = False
        super().handle(action, app)

    def change(self, row: str, step: int, pressed: bool, app: App) -> None:
        prefs, shelf = app.prefs, self.below
        if row in ("motion", "comments", "present"):
            name = {"motion": "calm", "comments": "chatty", "present": "present"}[row]
            setattr(prefs, name, not getattr(prefs, name))
            prefs.save()
            app.actor.still, app.canvas.present = prefs.calm, prefs.present
        elif row == "read":
            self.before = self.before or dict(prefs.places)
            key, was = shelf.game.key, self.before.get(shelf.game.key)
            choices = {"Unread": None, "Read": replace(was, finished=True) if was else Place(finished=True)}
            if was and was.under_way:           # going all the way round brings the place back
                choices = {"Unread": None, "Part read": was, "Read": choices["Read"]}
            names = list(choices)
            now = names.index(self._state(prefs.places.get(key)))
            prefs.say(key, choices[names[(now + step) % len(names)]], self.before)
            shelf.stock(app)
        elif pressed and row == "about":
            app.push(About(app))
        elif pressed and row == "forget" and prefs.places:
            if self.sure:
                prefs.forget()
                self.before = None
                shelf.stock(app)
                self.react(app, "gone")
            self.sure = not self.sure
