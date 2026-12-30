# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Three ways to look at the same collection: a bookcase, a list, and covers to flick through.

Each one draws the space between the top of the bookcase and the label underneath, and knows which
manual every direction leads to. What is in the collection, and what the other buttons do, is up to
shelf.py."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame

from . import pad
from .gallery import FLOW, SMALL as SHELVED, TINY, Flow, stand, turned
from .library import Game
from .screens import highlight
from .ui import (BLUE, BODY, CHOSEN, CHOSEN_LIT, DIM, INK, LAVENDER, LINE, PAPER, SMALL, TEXT, WIDTH,
                 Canvas, blend)

if TYPE_CHECKING:
    from .app import App
    from .shelf import Shelf

TOP, BOTTOM = 60, 406                           # under the top of the bookcase, and above the label
EASE, EASE_LIFT, EASE_FLOW = 95, 45, 80         # milliseconds to cover about two thirds of the way


class Layout:
    size = SHELVED                              # the kind of cover it needs
    skip = 8                                    # how many L2 and R2 pass when letters mean nothing
    shown = 8                                   # how many covers are in front of us at once
    spare = 0                                   # pixels it leaves empty above BOTTOM
    paces: dict[str, int] = {}

    def __init__(self, shelf: Shelf):
        self.shelf = shelf

    def fill(self) -> None:
        """The collection has changed."""

    def step(self, action: str) -> int:
        """The place that a direction leads to from here."""
        raise NotImplementedError

    def far(self, step: int) -> int:
        """The place a screenful away."""
        return max(0, min(len(self.shelf.games) - 1, self.shelf.cursor + step * self.skip))

    def follow(self, first: bool = False) -> None:
        """Bring the chosen one into view, or to the top if it is the first of its kind."""

    def settle(self) -> None:
        """Be there already."""

    def tick(self, gone: float, still: bool) -> bool:
        """Whether anything moved."""
        return False

    def near(self) -> list[int]:
        """Places in front of us, then those on either side."""
        raise NotImplementedError

    def rect(self, place: int, app: App) -> pygame.Rect:
        """Where a cover is on the screen at this moment."""
        raise NotImplementedError

    def draw(self, canvas: Canvas, app: App) -> None:
        raise NotImplementedError


def _towards(value: float, target: float, gone: float, ease: float, near: float) -> float:
    value += (target - value) * (1 - math.exp(-gone / ease))
    return target if abs(target - value) < near else value


def _jacket(canvas: Canvas, game: Game, rect: pygame.Rect, chosen: bool, named: bool = True) -> None:
    """What stands in for a cover: a gap where a manual ought to be, or a plain jacket until it is ready."""
    x, y, wide, tall = rect
    if game.manual:
        canvas.panel(rect, CHOSEN_LIT, CHOSEN, LINE)
    else:
        edge = BLUE if chosen else LINE
        canvas.box(rect, INK)
        for step in range(0, wide, 8):
            canvas.box((x + step, y, 4, 2), edge)
        for step in range(0, tall, 8):
            canvas.box((x, y + step, 2, 4), edge)
            canvas.box((x + wide - 2, y + step, 2, 4), edge)
    lines = canvas.wrap(game.name, wide - 16, SMALL)[:5] if named and wide > 60 else []
    for number, line in enumerate(lines):
        canvas.text(line, rect.centerx, rect.centery - (len(lines) - 1) * 10 + number * 20, SMALL,
                    TEXT if game.manual else DIM, centre=True)


# Cover out, on shelves -------------------------------------------------------------------------------------

class Bookcase(Layout):
    COLUMNS, ROWS = 4, 2
    LEFT, CELL = 16, 152                        # a column is a little wider than the widest cover
    PITCH = 173                                 # from shelf to shelf
    FLOOR = PITCH - 8                           # where covers stand, from the top of their shelf
    LIFT = 5                                    # pixels the chosen one is pulled off the shelf
    paces = {pad.LEFT: 130, pad.RIGHT: 130, pad.UP: 170, pad.DOWN: 170}

    def __init__(self, shelf: Shelf):
        super().__init__(shelf)
        self.rows: list[range] = []             # which places are on each shelf of the bookcase
        self.spots: list[tuple[int, int]] = []  # and the other way round: place -> (shelf, column)
        self.column = 0                         # where to come back to after a shorter shelf
        self.y = self.to_y = 0.0
        self.lift = 1.0

    def fill(self) -> None:
        """By system, each one starts a new shelf."""
        games, start, self.rows = self.shelf.games, 0, []
        apart = self.shelf.by_system and not self.shelf.found
        for place in range(1, len(games) + 1):
            if place in (len(games), start + self.COLUMNS) or apart and games[place].system != games[start].system:
                self.rows.append(range(start, place))
                start = place
        self.spots = [(row, column) for row, places in enumerate(self.rows) for column in range(len(places))]
        self.column = self.spots[self.shelf.cursor][1] if self.shelf.cursor < len(self.spots) else 0

    def step(self, action: str) -> int:
        cursor = self.shelf.cursor
        if action in (pad.LEFT, pad.RIGHT):
            cursor = max(0, min(len(self.spots) - 1, cursor + (1 if action == pad.RIGHT else -1)))
            self.column = self.spots[cursor][1]
            return cursor
        return self._climb(1 if action == pad.DOWN else -1)

    def far(self, step: int) -> int:
        return self._climb(step * self.ROWS)

    def _climb(self, step: int) -> int:
        """Up or down some shelves, in the same column. Some shelves are shorter than others."""
        now = self.spots[self.shelf.cursor][0]
        row = max(0, min(len(self.rows) - 1, now + step))
        return self.rows[row][min(self.column, len(self.rows[row]) - 1)] if row != now else self.shelf.cursor

    def follow(self, first: bool = False) -> None:
        """Keep the chosen shelf in view, moving as little as possible."""
        if not self.spots:
            self.to_y = 0.0
            return
        row, last = self.spots[self.shelf.cursor][0], max(0, len(self.rows) - self.ROWS)
        top = row if first else max(row - self.ROWS + 1, min(round(self.to_y / self.PITCH), row))
        self.to_y, self.lift = float(self.PITCH * max(0, min(last, top))), 0.0
        away = self.to_y - self.y
        if abs(away) > self.PITCH * 4:          # start close by instead of racing past everything
            self.y = self.to_y - math.copysign(self.PITCH * 1.5, away)

    def settle(self) -> None:
        self.y = self.to_y

    def tick(self, gone: float, still: bool) -> bool:
        if self.y == self.to_y and self.lift == 1.0:
            return False
        self.y = self.to_y if still else _towards(self.y, self.to_y, gone, EASE, 0.5)
        self.lift = 1.0 if still else _towards(self.lift, 1.0, gone, EASE_LIFT, 0.05)
        return True

    def near(self) -> list[int]:
        first, rows = round(self.to_y / self.PITCH), self.rows
        return [place for row in (*rows[first:first + self.ROWS * 2], *rows[max(0, first - self.ROWS):first])
                for place in row]

    def rect(self, place: int, app: App) -> pygame.Rect:
        picture = app.gallery.get(self.shelf.games[place])
        wide, tall = picture.get_size() if picture else stand((3, 4))
        row, column = self.spots[place]
        floor = TOP + row * self.PITCH - round(self.y) + self.FLOOR
        middle = self.LEFT + column * self.CELL + self.CELL // 2
        lift = round(self.LIFT * self.lift) if place == self.shelf.cursor else 0
        return pygame.Rect(middle - wide // 2, floor - tall - lift, wide, tall)

    def draw(self, canvas: Canvas, app: App) -> None:
        first, between = divmod(int(self.y), self.PITCH)
        for row in range(first, first + self.ROWS + bool(between)):
            top = TOP + row * self.PITCH - round(self.y)
            floor = top + self.FLOOR
            canvas.shade((0, floor + 8, WIDTH, 26))
            here = self.rows[row] if row < len(self.rows) else range(0)
            if self.shelf.cursor in here:
                canvas.glow(self.rect(self.shelf.cursor, app), BLUE, 50 * math.ceil(3 * self.lift))
            canvas.box((0, floor, WIDTH, 2), blend(LINE, LAVENDER, 0.4))
            canvas.box((0, floor + 2, WIDTH, 6), LINE)
            canvas.box((0, floor + 6, WIDTH, 2), blend(LINE, INK, 0.5))
            for place in here:
                self._draw_cover(canvas, app, place)

    def _draw_cover(self, canvas: Canvas, app: App, place: int) -> None:
        game, chosen = self.shelf.games[place], place == self.shelf.cursor
        rect, picture = self.rect(place, app), app.gallery.get(game)
        if game.manual:
            x, y, wide, tall = rect
            if app.prefs.ribbon(game.key):
                canvas.ribbon(x + wide - 24, y - 2)
            canvas.box((x - 2, y - 2, wide + 6, tall + 2), BLUE if chosen else INK)
            canvas.box((x + wide, y + 1, 2, tall - 1), PAPER)       # the edges of its pages
        if picture:
            canvas.surface.blit(picture, rect)
        else:
            _jacket(canvas, game, rect, chosen)


# Names and systems ------------------------------------------------------------------------------------------

class Catalogue(Layout):
    size = TINY
    ROW, SHOWN = 57, 6
    skip = shown = SHOWN
    spare = 2                                   # rather than the first few pixels of the next row
    paces = {pad.UP: 100, pad.DOWN: 100, pad.LEFT: 220, pad.RIGHT: 220}

    def __init__(self, shelf: Shelf):
        super().__init__(shelf)
        self.y = self.to_y = 0.0

    def step(self, action: str) -> int:
        if action in (pad.LEFT, pad.RIGHT):
            return self.far(1 if action == pad.RIGHT else -1)
        return max(0, min(len(self.shelf.games) - 1, self.shelf.cursor + (1 if action == pad.DOWN else -1)))

    def follow(self, first: bool = False) -> None:
        row, last = self.shelf.cursor, max(0, len(self.shelf.games) - self.SHOWN)
        top = row if first else max(row - self.SHOWN + 1, min(round(self.to_y / self.ROW), row))
        self.to_y = float(self.ROW * max(0, min(last, top)))
        away = self.to_y - self.y
        if abs(away) > self.ROW * 12:
            self.y = self.to_y - math.copysign(self.ROW * 4, away)

    def settle(self) -> None:
        self.y = self.to_y

    def tick(self, gone: float, still: bool) -> bool:
        if self.y == self.to_y:
            return False
        self.y = self.to_y if still else _towards(self.y, self.to_y, gone, EASE * 0.7, 0.5)
        return True

    def near(self) -> list[int]:
        first, count = round(self.to_y / self.ROW), len(self.shelf.games)
        return [*range(first, min(count, first + self.SHOWN * 2)), *range(max(0, first - self.SHOWN), first)]

    def rect(self, place: int, app: App) -> pygame.Rect:
        picture = app.gallery.get(self.shelf.games[place], TINY)
        wide, tall = picture.get_size() if picture else (36, 48)
        top = TOP + 2 + place * self.ROW - round(self.y)
        return pygame.Rect(50 - wide // 2, top + (self.ROW - tall) // 2, wide, tall)

    def draw(self, canvas: Canvas, app: App) -> None:
        first, cursor = int(self.y // self.ROW), self.shelf.cursor
        if self.shelf.games:
            highlight(canvas, (14, TOP + 3 + cursor * self.ROW - round(self.y), WIDTH - 28, self.ROW - 2))
        for place in range(first, min(len(self.shelf.games), first + self.SHOWN + 1)):
            game, chosen, rect = self.shelf.games[place], place == cursor, self.rect(place, app)
            picture = app.gallery.get(game, TINY)
            if picture:
                canvas.box(rect.inflate(4, 4), INK)
                canvas.surface.blit(picture, rect)
            else:
                _jacket(canvas, game, rect, chosen)
            y = TOP + 2 + place * self.ROW - round(self.y)
            used = [self._note(canvas, note, y + down) for note, down in zip(self.shelf.progress(app, game), (18, 39))]
            canvas.text(canvas.fit(game.name, WIDTH - 116 - used[0], BODY, True), 88, y + 18, BODY, TEXT, chosen)
            canvas.text(canvas.fit(app.system_name(game.system), WIDTH - 116 - used[1], SMALL), 88, y + 39, SMALL, DIM)

    @staticmethod
    def _note(canvas: Canvas, note: tuple[str, bool], y: int) -> int:
        """Something known about a manual, against the right-hand side. Returns the room it took."""
        text, ribbon = note
        if not text:
            return 12
        wide = canvas.text(text, WIDTH - 28, y, SMALL, TEXT if ribbon else DIM, right=True)
        if ribbon:
            canvas.icon("bookmark", WIDTH - 28 - wide - 22, y - 8, 1)
        return wide + (42 if ribbon else 20)


# One at a time, with its neighbours turned away on either side ------------------------------------------------

class CoverFlow(Layout):
    size = FLOW
    skip = shown = 5
    GROUND = 316                                # where covers stand
    GAP, NEXT, SEEN = 176, 50, 4                # to the first neighbour, to each one after that, and how many
    paces = {pad.LEFT: 170, pad.RIGHT: 170, pad.UP: 170, pad.DOWN: 170}

    def __init__(self, shelf: Shelf):
        super().__init__(shelf)
        self.at = 0.0                           # the place in the middle, or somewhere between two of them

    def step(self, action: str) -> int:
        step = 1 if action in (pad.RIGHT, pad.DOWN) else -1
        return max(0, min(len(self.shelf.games) - 1, self.shelf.cursor + step))

    def follow(self, first: bool = False) -> None:
        away = self.shelf.cursor - self.at
        if abs(away) > 4:                       # the last few are enough to see which way it went
            self.at = self.shelf.cursor - math.copysign(3, away)

    def settle(self) -> None:
        self.at = float(self.shelf.cursor)

    def tick(self, gone: float, still: bool) -> bool:
        if self.at == self.shelf.cursor:
            return False
        self.at = float(self.shelf.cursor) if still else _towards(self.at, self.shelf.cursor, gone, EASE_FLOW, 0.012)
        return True

    def near(self) -> list[int]:
        cursor, count = self.shelf.cursor, len(self.shelf.games)
        beside = (cursor + side * away for away in range(1, self.SEEN + 5) for side in (1, -1))
        return [cursor, *(place for place in beside if 0 <= place < count)]

    def rect(self, place: int, app: App) -> pygame.Rect:
        cover = app.gallery.get(self.shelf.games[place], FLOW)
        wide, tall = cover.size if cover else (180, 240)
        return pygame.Rect(WIDTH // 2 - wide // 2, self.GROUND - tall, wide, tall)

    def draw(self, canvas: Canvas, app: App) -> None:
        canvas.stage(TOP, self.GROUND, BOTTOM)
        games, middle = self.shelf.games, round(self.at)
        near = [place for place in range(middle - self.SEEN - 1, middle + self.SEEN + 2) if 0 <= place < len(games)]
        for place in sorted(near, key=lambda place: -abs(place - self.at)):     # the middle one goes on last
            self._draw_cover(canvas, app, place)

    def _draw_cover(self, canvas: Canvas, app: App, place: int) -> None:
        game, away = self.shelf.games[place], place - self.at
        side, turn = (1 if away > 0 else -1), min(1.0, abs(away))
        x = WIDTH // 2 + side * (self.GAP * turn + self.NEXT * max(0.0, abs(away) - 1))
        cover: Flow | None = app.gallery.get(game, FLOW)
        if turn < 0.02:
            rect = self.rect(place, app)
            canvas.glow(rect, BLUE, 110)
            if cover:
                if app.prefs.ribbon(game.key):
                    canvas.ribbon(rect.right - 24, rect.y - 2)
                canvas.box((rect.x - 2, rect.y - 2, rect.w + 4, rect.h + 2), BLUE)
                canvas.surface.blit(cover.front, rect)
            else:
                _jacket(canvas, game, rect, True)
            return
        if not cover:                           # a plain card, turned as far as a cover would be
            wide, tall = round(180 - 100 * turn), round(240 - 36 * turn)
            card = pygame.Rect(round(x - wide / 2), self.GROUND - tall, wide, tall)
            _jacket(canvas, game, card, False, named=False)
            return
        if turn == 1.0:
            image = cover.right if side > 0 else cover.left
            top = cover.top
        else:
            image, top = turned(cover.front, cover.size[1], side * turn, 4)
        canvas.surface.blit(image, (round(x - image.get_width() / 2), self.GROUND - top))


LAYOUTS = {"shelf": Bookcase, "list": Catalogue, "flow": CoverFlow}
