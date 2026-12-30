# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Drawing primitives and the visual language, shared with memROMry. Knows nothing about manuals."""

from __future__ import annotations

import math
import os
import random
from collections import OrderedDict

import pygame

from . import NAME
from .sprites import Art, ready

WIDTH, HEIGHT = 640, 480                    # the smallest canvas; every layout starts from it
MARGIN = 20
HEADER, FOOTER = 70, 40

NIGHT, DUSK = (9, 9, 38), (44, 24, 88)      # the backdrop, from deep blue at the top to purple
WALL, WAINSCOT = (17, 11, 36), (30, 20, 58)  # behind the bookcase: darker, so that the covers stand out
FLOOR = (13, 9, 36)                         # the polished ground under a flow of covers
MIDNIGHT = (12, 8, 26)                      # behind the pages of a manual
PANEL, PANEL_LIT = (34, 24, 64), (46, 33, 84)
CHOSEN, CHOSEN_LIT = (38, 42, 98), (42, 49, 110)
LINE = (88, 70, 142)
TEXT = (248, 243, 255)
DIM = (212, 201, 238)
BLUE = (146, 206, 255)                      # the accent: where memROMry is pink, eManuAL is blue
LAVENDER = (201, 180, 255)
RIBBON = (255, 128, 140)                    # a page to come back to, and nothing else
MINT = (156, 238, 208)
PAPER = (250, 240, 214)                     # the edges of pages
INK = (28, 16, 50)                          # text on a pale fill
KEYS = {"A": (255, 126, 122), "B": (255, 214, 96)}      # the buttons that are not lavender

SMALL, BODY = 16, 18
FONTS = os.path.join(os.path.dirname(__file__), "fonts")
BUBBLE_TEXT = 492                           # room for one line in the bubble above a list
SEAT = 29                                   # the row of AL's picture that rests on a ledge
SPILL = 16                                  # how far the light around the logo reaches
RING = ((0, -12), (8, -8), (12, 0), (8, 8), (0, 12), (-8, 8), (-12, 0), (-8, -8))


def count_text(count: int, noun: str) -> str:
    return f"{count:,} {noun}{'' if count == 1 else 's'}"


def printable(text: str) -> str:
    """File names can hold anything, including bytes that are not valid text."""
    text = text.encode("utf-8", "replace").decode("utf-8")
    return "".join(c if c.isprintable() else "?" for c in text)


def spin(now: int, calm: bool) -> int:
    """How far round a spinner is. It has to move even with reduced motion, or it looks stuck, but not as fast."""
    return now // (160 if calm else 90)


def blend(a: tuple, b: tuple, share: float) -> tuple:
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


def enlargement(wide: int, tall: int) -> float:
    """How many pixels of this screen there are to one of ours. It goes up in halves, because everything is
    drawn in squares of two: they become three pixels, or four, and stay as sharp as they were."""
    return max(1.0, math.floor(2 * min(wide / WIDTH, tall / HEIGHT)) / 2)


class Canvas:
    """Everything here is measured as if a pixel were as big as it is on a 640 by 480 screen, and drawn with all
    the pixels there really are. The surface has as many as the screen, so covers, pages and words are never enlarged."""

    def __init__(self, fallback_fonts: tuple[str, ...] = ()):
        self.turned, self.screen, self.zoom = "", (0, 0), 1.0
        self.art = Art()
        self.cast: tuple[str, int, int, int] | None = None      # AL: move, left, top, scale, all in real pixels
        self.present = True
        self._fallback = next((p for p in fallback_fonts if os.path.exists(p)), None)
        self._fonts: dict[tuple, pygame.font.Font] = {}
        self._texts: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self._shapes: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self.resize(WIDTH, HEIGHT)

    @property
    def present(self) -> bool:
        """False when somebody has asked AL to stay away, and always in a version without him."""
        return self._wanted and bool(self.art.moves)

    @present.setter
    def present(self, wanted: bool) -> None:
        self._wanted = wanted

    def resize(self, wide: int, tall: int) -> None:
        """Fill a screen of this many pixels."""
        self.screen, self.zoom = (wide, tall), enlargement(wide, tall)
        self.unit = round(2 * self.zoom)        # the side of one square of a drawing, in real pixels
        self._texts.clear(), self._shapes.clear()
        self.turn(self.turned)

    def turn(self, way: str) -> None:
        """Lay things out for a handheld that is level, or held upright after turning it "left" or "right".
        Upright there is less room across, so the header, the footer and AL's bubble each hold two lines."""
        self.turned = way
        wide, tall = self.screen
        small = min(1.0, wide / WIDTH, tall / HEIGHT)           # a smaller screen gets a reduced picture
        wide, tall = round(wide / small), round(tall / small)
        self.level = round(wide / self.zoom), round(tall / self.zoom)       # how big we are when nobody turns us
        self.wide, self.tall = self.level[::-1] if way else self.level
        self.narrow = self.wide < WIDTH
        self.head, self.foot, self.talk = (92, 72, 332) if self.narrow else (HEADER, FOOTER, BUBBLE_TEXT)
        self.drop = 0 if self.narrow else (self.tall - HEIGHT) // 2         # to the middle of a taller screen
        self.surface = pygame.Surface((tall, wide) if way else (wide, tall))

    # From our measurements to real pixels, and back ----------------------------------

    def at(self, value: float) -> int:
        return math.floor(value * self.zoom + 0.5)

    def spot(self, rect) -> pygame.Rect:
        """Edges are rounded rather than sizes, so that whatever touches here still touches there."""
        x, y, wide, tall = rect
        left, top = self.at(x), self.at(y)
        return pygame.Rect(left, top, self.at(x + wide) - left, self.at(y + tall) - top)

    def size(self, image: pygame.Surface) -> tuple[int, int]:
        """How much room a picture takes up."""
        return round(image.get_width() / self.zoom), round(image.get_height() / self.zoom)

    def put(self, image: pygame.Surface, x: float, y: float) -> None:
        """A picture that has been made for this screen."""
        self.surface.blit(image, (self.at(x), self.at(y)))

    def clip(self, rect=None) -> None:
        self.surface.set_clip(rect and self.spot(rect))

    # Text ---------------------------------------------------------------------------

    def _font(self, size: int, bold: bool, text: str) -> pygame.font.Font:
        size = round(size * self.zoom)
        path = os.path.join(FONTS, f"DejaVuSans{'-Bold' if bold else ''}.ttf")
        font = self._fonts.get((path, size))
        if font is None:
            font = self._fonts[path, size] = pygame.font.Font(path, size)
        if self._fallback and not text.isascii() and None in font.metrics(text):
            key = (self._fallback, size)
            if key not in self._fonts:
                self._fonts[key] = pygame.font.Font(self._fallback, size)
            return self._fonts[key]
        return font

    def width(self, text: str, size: int = BODY, bold: bool = False) -> int:
        text = printable(text)
        return math.ceil(self._font(size, bold, text).size(text)[0] / self.zoom)

    def text(self, text: str, x: int, y: int, size: int = BODY, colour=TEXT,
             bold: bool = False, right: bool = False, centre: bool = False) -> int:
        """Draw one line and return its width. y is the vertical middle of the line."""
        text = printable(text)
        key = (text, size, colour, bold)
        image = self._texts.get(key)
        if image is None:
            image = self._font(size, bold, text).render(text, True, colour)
            self._texts[key] = image
            if len(self._texts) > 240:
                self._texts.popitem(last=False)
        else:
            self._texts.move_to_end(key)
        return self._write(image, x, self.at(y) - image.get_height() // 2, right, centre)

    def _write(self, image: pygame.Surface, x: float, top: int, right: bool, centre: bool) -> int:
        wide, left = image.get_width(), self.at(x)
        self.surface.blit(image, (left - wide if right else left - wide // 2 if centre else left, top))
        return math.ceil(wide / self.zoom)

    def _word(self, text: str, scale: int = 2, colour=TEXT) -> pygame.Surface:
        return self.art.word(text, int(scale * self.zoom), colour)

    def spelled(self, text: str) -> int:
        """How wide something is in the pixel lettering."""
        return math.ceil(self._word(text).get_width() / self.zoom)

    def pixels(self, text: str, x: int, y: int, scale: int = 2, colour=TEXT,
               right: bool = False, centre: bool = False) -> int:
        """The pixel lettering, for names and headings. y is the middle of a capital letter."""
        return self._write(self._word(text, scale, colour), x, self.at(y) - 7 * int(scale * self.zoom) // 2, right, centre)

    def heading(self, text: str, x: int, y: int, width: int, colour=TEXT, centre: bool = False) -> int:
        """Pixel lettering where it can spell the title and fits; the reading font otherwise."""
        if self.art.can_write(text) and self.spelled(text) <= width:
            return self.pixels(text, x, y, 2, colour, centre=centre)
        return self.text(self.fit(text, width, BODY, True), x, y, BODY, colour, True, centre=centre)

    def heading_width(self, text: str) -> int:
        return self.spelled(text) if self.art.can_write(text) else self.width(text, BODY, True)

    def ribbon(self, x: int, y: int) -> None:
        """A bookmark, sticking out of the top of whatever is at y."""
        self.box((x - 2, y - 12, 14, 12), INK)
        self.box((x, y - 10, 10, 10), RIBBON)
        self.box((x, y - 10, 2, 10), blend(RIBBON, (255, 255, 255), 0.4))

    def name(self, x: int, y: int, centre: bool = False) -> int:
        """The logo, or plain lettering in a version without it."""
        if not self.art.logo:
            return self.pixels(NAME, x, y, 3, TEXT, centre=centre)
        logo = self.art.sign(self.zoom)
        wide, tall = self.size(logo)
        self.put(logo, x - (wide - SPILL) // 2 if centre else x, y - tall // 2)
        return wide - SPILL

    def fit(self, text: str, width: int, size: int = BODY, bold: bool = False) -> str:
        """Shorten in the middle: the end of a file name (region, disc, type) matters."""
        if self.width(text, size, bold) <= width:
            return text
        low, high = 0, len(text)
        while low < high:
            keep = (low + high + 1) // 2
            if self.width(_squeeze(text, keep), size, bold) <= width:
                low = keep
            else:
                high = keep - 1
        return _squeeze(text, low)

    def wrap(self, text: str, width: int, size: int = BODY, bold: bool = False) -> list[str]:
        lines, line = [], ""
        for word in text.split(" "):
            trial = f"{line} {word}" if line else word
            if self.width(trial, size, bold) <= width:
                line = trial
                continue
            if line:
                lines.append(line)
            while self.width(word, size, bold) > width:       # one very long word
                cut = next(n for n in range(len(word), 0, -1)
                           if n == 1 or self.width(word[:n], size, bold) <= width)
                lines.append(word[:cut])
                word = word[cut:]
            line = word
        return lines + [line]

    # Shapes -------------------------------------------------------------------------

    def box(self, rect, colour, outline: int = 0) -> None:
        pygame.draw.rect(self.surface, colour, self.spot(rect), self.at(outline))

    def _shape(self, key: tuple, draw) -> pygame.Surface:
        """Anything with a gradient or a glow is drawn once and kept. All of it is in real pixels."""
        image = self._shapes.get(key)
        if image is None:
            image = self._shapes[key] = ready(draw(*key[1:], self.unit))
            if len(self._shapes) > 60:
                self._shapes.popitem(last=False)
        else:
            self._shapes.move_to_end(key)
        return image

    def panel(self, rect, top=PANEL_LIT, bottom=PANEL, edge=LINE) -> None:
        """A softly lit panel with stepped pixel corners."""
        x, y, wide, tall = self.spot(rect)
        self.surface.blit(self._shape(("panel", wide, tall, top, bottom, edge), _panel), (x, y))

    def glow(self, rect, colour=BLUE, strength: int = 90) -> None:
        x, y, wide, tall = self.spot(rect)
        spread = 8 * self.unit
        self.surface.blit(self._shape(("glow", wide, tall, colour, strength), _glow), (x - spread, y - spread))

    def shade(self, rect) -> None:
        """The shadow under something."""
        x, y, wide, tall = self.spot(rect)
        self.surface.blit(self._shape(("shade", wide, tall), _shade), (x, y))

    def halo(self, x: int, y: int, wide: int, tall: int, colour=BLUE, strength: int = 70) -> None:
        """A round pool of light, centred on a point."""
        wide, tall = self.at(wide), self.at(tall)
        image = self._shape(("halo", wide, tall, colour, strength), _halo)
        self.surface.blit(image, (self.at(x) - wide // 2, self.at(y) - tall // 2))

    def stage(self, top: int, ground: int, bottom: int, scale: float = 1.0) -> None:
        """Light on the backdrop, and a polished floor. Ready mixed, because covers move over it. scale is how
        much bigger than usual the covers are."""
        size, light = self.surface.get_size(), (self.at(460 * scale), self.at(330 * scale), self.at(290 * scale))
        image = self._shape(("stage", *size, self.at(top), self.at(ground), self.at(bottom), light), _stage)
        self.put(image, 0, top)

    def icon(self, name: str, x: int, y: int, scale: int = 2) -> None:
        self.put(self.art.icon(name, scale * self.zoom), x, y)

    def pill(self, text: str, right: int, y: int, icon: str = "") -> int:
        """A small label over a page. Returns its left edge."""
        wide = self.spelled(text) + 26 + (22 if icon else 0)
        self.panel((right - wide, y, wide, 30), CHOSEN_LIT, CHOSEN, LAVENDER)
        if icon:
            self.icon(icon, right - wide + 9, y + 7, 1)
        self.pixels(text, right - wide + 13 + (22 if icon else 0), y + 15, 2, TEXT)
        return right - wide

    def spinner(self, x: int, y: int, step: int, scale: int = 1) -> None:
        """Something is on its way: a ring of eight squares that light up one after another."""
        side = 6 * scale
        for place, (across, down) in enumerate(RING):
            colour = blend(BLUE, LINE, min(1.0, (step - place) % 8 / 5))
            self.box((x + across * scale - side // 2, y + down * scale - side // 2, side, side), colour)

    def waiting(self, text: str, x: int, y: int, step: int) -> None:
        """The same with a word beside it, on a panel around a point."""
        wide = self.spelled(text) + 74
        self.glow((x - wide // 2, y - 24, wide, 48))
        self.panel((x - wide // 2, y - 24, wide, 48), CHOSEN_LIT, CHOSEN, LAVENDER)
        self.spinner(x - wide // 2 + 28, y, step)
        self.pixels(text, x - wide // 2 + 54, y, 2, TEXT)

    # Furniture ----------------------------------------------------------------------

    def backdrop(self, quiet: bool = True) -> None:
        """Every screen starts here. quiet is for screens full of words: the same stars, further away."""
        self.cast = None
        self.surface.blit(self._shape(("backdrop", quiet, *self.surface.get_size()), _backdrop), (0, 0))

    def wall(self) -> None:
        """Or here, when there are covers standing in front of it."""
        self.cast = None
        self.surface.blit(self._shape(("wall", *self.surface.get_size()), _wall), (0, 0))

    def al(self, move: str, x: int, y: int, scale: int, seated: bool = False) -> int:
        """Put AL on this screen, with x his centre line and y the ground under his shoes, or the ledge
        he is sitting on. Returns his left edge, or the edge of the screen if he has been asked to stay away."""
        if not self.present:
            return self.wide - 2
        size = int(scale * self.zoom)           # whole numbers only, or his pixels would not be square
        self.cast = (move, self.at(x) - 22 * size, self.at(y) - (SEAT if seated else 38) * size, size)
        return x - 22 * scale

    def standing(self, move: str, line: str, ground: int = 272) -> None:
        """AL at his largest, for the moments when there is nothing else to look at."""
        middle, ground = self.wide // 2, ground + self.drop
        self.halo(middle, ground - 102, 420, 300)
        if not self.present:                    # a booklet with nobody in it
            self.icon("missing" if move == "offended" else "manual", middle - 64, ground - 124, 8)
        self.al(move, middle, ground, 5)
        self.box((middle - 120, ground, 240, 2), LAVENDER)
        self.box((middle - 120, ground + 2, 240, 4), LINE)
        if line:
            edge = 20 if self.narrow else (self.wide - 520) // 2
            self.bubble(line, (edge, self.drop + 20, self.wide - 2 * edge, 56 if self.narrow else 36), "down", BODY)

    def speech(self, line: str) -> int:
        """How tall his bubble has to be when it is as wide as it can be."""
        return 28 if self.width(line, SMALL) <= self.talk else 48

    def bubble(self, text: str, rect, tail: str, size: int = SMALL) -> None:
        """A speech bubble. tail is the side AL is on. Without him there is nobody to say it."""
        if not self.present:
            return
        x, y, wide, tall = rect
        self.panel(rect, (62, 45, 108), (54, 38, 96), LAVENDER)
        middle = y + tall // 2
        for step in range(5):                   # a stepped tail, two pixels at a time
            half = max(0, 8 - step * 2)
            if tail == "down":
                left, down = x + wide // 2, y + tall - 2 + step * 2
                self.box((left - half - 2, down, half * 2 + 4, 2), LAVENDER)
                self.box((left - half, down, half * 2, 2), (54, 38, 96))
            else:
                left = x + wide - 2 + step * 2 if tail == "right" else x - step * 2
                self.box((left, middle - half - 2, 2, half * 2 + 4), LAVENDER)
                self.box((left, middle - half, 2, half * 2), (58, 41, 102))
        lines = self.wrap(text, wide - 24, size)
        top = middle - (len(lines) - 1) * (size + 4) // 2
        for number, line in enumerate(lines):
            self.text(line, x + 12, top + number * (size + 4), size, TEXT)

    def header(self, title: str, note: str, line: str, move: str) -> None:
        """The top of every list: a title, and AL sitting on a shelf saying something."""
        self.backdrop()
        self.box((0, self.head - 2, self.wide, 2), LINE)
        self.box((0, self.head, self.wide, 2), INK)
        x, y = self.wide - 54, self.head - 18
        if self.present:
            self.halo(x, y - 22, 150, 96)
            for across, down, wide, tall, colour in ((-44, 0, 88, 2, LAVENDER), (-44, 2, 88, 4, LINE),
                                                     (-36, 6, 6, 4, LINE), (30, 6, 6, 4, LINE)):
                self.box((x + across, y + down, wide, tall), colour)
        line = line if self.present else ""
        self.al(move, x, y + 1, 2, seated=True)
        height = 18 if line else self.head // 2 - 1
        taken = self.text(note, self.wide - 114, height, SMALL, DIM, right=True) + 16 if note else 0
        self.heading(title, MARGIN, height, self.wide - 134 - taken)
        if line:
            tall = self.speech(line)
            self.bubble(line, (self.wide - self.talk - 136, (self.head + 26 - tall) // 2, self.talk + 24, tall), "right")

    def key(self, label: str) -> int:
        return max(26, self.spelled(label) + 14)

    def button(self, label: str, x: int, y: int, right: bool = False) -> int:
        """A picture of a button on the handheld. Returns its width."""
        wide = self.key(label)
        x -= wide if right else 0
        tone = KEYS.get(label, LAVENDER)
        self.panel((x, y - 13, wide, 26), blend(tone, (255, 255, 255), 0.25), tone, blend(tone, INK, 0.35))
        self.pixels(label, x + wide // 2, y, 2, INK, centre=True)
        return wide

    def footer(self, hints: list[tuple[str, str]], place: str = "", tools: tuple = (), more: int = 0) -> int:
        """What the buttons do. tools go against the right-hand side, so they stay put while the hints change.
        more is how many extra lines there are for hints. Returns where it starts."""
        foot = self.foot + 32 * more
        top, lines = self.tall - foot, foot > FOOTER
        self.box((0, top, self.wide, foot), INK)
        self.box((0, top, self.wide, 2), LINE)
        x, middle, edge = 14, top + (20 if lines else 21), self.wide - 14
        if more and self.present and not self.narrow:
            edge -= 86                          # AL's feet are in front of the first line
        for button, label in hints:
            if lines and x > 14 and x + self.key(button) + 7 + self.width(label, SMALL) > edge:
                x, middle, edge = 14, middle + 32, self.wide - 14
            x += self.button(button, x, middle) + 7
            x += self.text(label, x, middle, SMALL, TEXT) + 15
        x = self.wide - 14
        for button, label in reversed(tools):
            x -= self.text(label, x, middle, SMALL, TEXT, right=True) + 7
            x -= self.button(button, x, middle, right=True) + 17
        if place:
            self.text(place, x, middle, SMALL, DIM, right=True)
        return top

    def progress(self, rect: tuple[int, int, int, int], done: int, total: int) -> None:
        """Always beside words that say the same."""
        x, y, wide, tall = rect
        self.box(rect, LINE)
        self.box((x, y, round(wide * done / max(1, total)), tall), BLUE)

    def message(self, title: str, body: str, top: int = 150) -> None:
        top += self.drop
        self.heading(title, self.wide // 2, top, self.wide - 40, centre=True)
        for line in self.wrap(body, self.wide - 60 if self.narrow else 500):
            top += 26
            self.text(line, self.wide // 2, top + 12, BODY, DIM, centre=True)


def _squeeze(text: str, keep: int) -> str:
    tail = keep // 2
    return text[:keep - tail] + "\u2026" + (text[-tail:] if tail else "")


# Pictures drawn once -----------------------------------------------------------------------------
# In real pixels. unit is the side of one square of a drawing: 2 on a screen of 640 by 480.

def _night(top: tuple, bottom: tuple, wide: int, tall: int, unit: int) -> pygame.Surface:
    image = pygame.Surface((wide, tall))
    for y in range(0, tall, 2 * unit):          # bands, so the gradient looks drawn rather than smooth
        image.fill(blend(top, bottom, y / tall), (0, y, wide, 2 * unit))
    return image


def _crowd(count: int, wide: int, tall: int, unit: int) -> int:
    """As many stars for their size as there are on the smallest screen."""
    return round(count * wide * tall * 4 / (WIDTH * HEIGHT * unit * unit))


def _wall(wide: int, tall: int, unit: int) -> pygame.Surface:
    """Midnight, with a few pixel stars."""
    image, stars = _night(WALL, WAINSCOT, wide, tall, unit), random.Random(86)
    for _ in range(_crowd(46, wide, tall, unit)):
        x, y = stars.randrange(0, wide, unit), stars.randrange(0, tall - FOOTER * unit // 2, unit)
        image.fill(stars.choice(((54, 40, 96), (60, 52, 116), (66, 74, 140))), (x, y, unit, unit))
    return image


def _backdrop(quiet: bool, wide: int, tall: int, unit: int) -> pygame.Surface:
    """A deep blue night turning purple, with stars at three distances and a faint drift of light."""
    image = _night(NIGHT, DUSK, wide, tall, unit)
    stars = random.Random(86)
    drift = pygame.Surface((40, 30), pygame.SRCALPHA)
    for x in range(40):
        for y in range(30):                     # a band of haze from the bottom left to the top right
            away = abs(y - (24 - x * 0.5)) / 9
            drift.set_at((x, y), (104, 84, 214, round(46 * max(0.0, 1 - away) * stars.uniform(0.55, 1))))
    image.blit(pygame.transform.smoothscale(drift, (wide, tall)), (0, 0))
    for count, colours in ((110, ((84, 78, 158), (96, 84, 176))), (52, ((146, 144, 226), (176, 150, 232))),
                           (15, ((206, 214, 255), (236, 214, 255)))):
        for _ in range(_crowd(count, wide, tall, unit)):
            # Only the faintest are ever behind the words above the footer.
            below = (FOOTER + (0 if count == 110 else 44)) * unit // 2
            x, y = stars.randrange(0, wide, unit), stars.randrange(0, tall - below, unit)
            colour = stars.choice(colours)
            if quiet and count != 110:
                image.fill(blend(colour, DUSK, 0.7), (x, y, unit, unit))
            elif count != 15:
                image.fill(colour, (x, y, unit, unit))
            else:                               # the nearest ones twinkle
                image.fill(blend(colour, DUSK, 0.55), (x - unit, y, 3 * unit, unit))
                image.fill(blend(colour, DUSK, 0.55), (x, y - unit, unit, 3 * unit))
                image.fill(colour, (x, y, unit, unit))
    return image


def _panel(wide: int, tall: int, top: tuple, bottom: tuple, edge: tuple, unit: int) -> pygame.Surface:
    image = pygame.Surface((wide, tall), pygame.SRCALPHA)

    def row(y: int, height: int) -> int:        # how far the corner steps in on this row
        near = min(y, height - 1 - y)
        return 2 * unit if near < unit else unit if near < 2 * unit else 0
    for y in range(tall):
        inset = row(y, tall)
        image.fill(edge, (inset, y, wide - 2 * inset, 1))
    inner = tall - 2 * unit
    for y in range(inner):
        inset = row(y, inner)
        colour = blend(top, bottom, y / max(1, inner - 1))
        if y < unit:
            colour = blend(colour, edge, 0.35)  # light catching the upper lip
        image.fill(colour, (unit + inset, y + unit, wide - 2 * unit - 2 * inset, 1))
    return image


def _stage(wide: int, tall: int, top: int, ground: int, bottom: int, light: tuple, unit: int) -> pygame.Surface:
    image = _backdrop(False, wide, tall, unit).subsurface((0, top, wide, bottom - top)).copy()
    across, down, above = light                 # the pool of light, and how far it reaches over the ground
    image.blit(_halo(across, down, BLUE, 46, unit), (wide // 2 - across // 2, ground - top - above))
    image.fill(FLOOR, (0, ground - top, wide, bottom - ground))
    image.fill(LINE, (0, ground - top, wide, unit))
    return image


def _glow(wide: int, tall: int, colour: tuple, strength: int, unit: int) -> pygame.Surface:
    wide, tall = wide + 16 * unit, tall + 16 * unit
    small = pygame.Surface((wide // (2 * unit), tall // (2 * unit)), pygame.SRCALPHA)
    small.fill((*colour, 0))
    pygame.draw.rect(small, (*colour, strength), (3, 3, small.get_width() - 6, small.get_height() - 6),
                     border_radius=3)
    soft = pygame.transform.smoothscale(small, (max(1, small.get_width() // 2), max(1, small.get_height() // 2)))
    return pygame.transform.smoothscale(soft, (wide, tall))


def _shade(wide: int, tall: int, unit: int) -> pygame.Surface:
    image = pygame.Surface((wide, tall), pygame.SRCALPHA)
    for y in range(0, tall, unit):
        image.fill((6, 3, 16, round(120 * (1 - y / tall))), (0, y, wide, unit))
    return image


def _halo(wide: int, tall: int, colour: tuple, strength: int, unit: int) -> pygame.Surface:
    small = pygame.Surface((32, 32), pygame.SRCALPHA)
    for x in range(32):
        for y in range(32):
            away = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5 / 15.5
            small.set_at((x, y), (*colour, round(strength * max(0.0, 1 - away) ** 1.6)))
    return pygame.transform.smoothscale(small, (wide, tall))

