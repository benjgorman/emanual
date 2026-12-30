# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Drawing primitives and the visual language, shared with memROMry. Knows nothing about manuals."""

from __future__ import annotations

import os
import random
from collections import OrderedDict

import pygame

from . import NAME
from .sprites import Art, ready

WIDTH, HEIGHT = 640, 480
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


class Canvas:
    def __init__(self, fallback_fonts: tuple[str, ...] = ()):
        self.turn("")
        self.art = Art()
        self.cast: tuple[str, int, int, int] | None = None      # AL: move, left, top, scale
        self.present = True
        self._fallback = next((p for p in fallback_fonts if os.path.exists(p)), None)
        self._fonts: dict[tuple, pygame.font.Font] = {}
        self._texts: OrderedDict[tuple, pygame.Surface] = OrderedDict()
        self._shapes: OrderedDict[tuple, pygame.Surface] = OrderedDict()

    @property
    def present(self) -> bool:
        """False when somebody has asked AL to stay away, and always in a version without him."""
        return self._wanted and bool(self.art.moves)

    @present.setter
    def present(self, wanted: bool) -> None:
        self._wanted = wanted

    def turn(self, way: str) -> None:
        """Lay things out for a handheld that is level, or held upright after turning it "left" or "right".
        Upright there is less room across, so the header, the footer and AL's bubble each hold two lines."""
        self.turned = way
        self.wide, self.tall = (HEIGHT, WIDTH) if way else (WIDTH, HEIGHT)
        self.head, self.foot, self.talk = (92, 72, 332) if way else (HEADER, FOOTER, BUBBLE_TEXT)
        self.surface = pygame.Surface((self.wide, self.tall))

    # Text ---------------------------------------------------------------------------

    def _font(self, size: int, bold: bool, text: str) -> pygame.font.Font:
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
        return self._font(size, bold, text).size(text)[0]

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
        left = x - image.get_width() if right else x - image.get_width() // 2 if centre else x
        self.surface.blit(image, (left, y - image.get_height() // 2))
        return image.get_width()

    def pixels(self, text: str, x: int, y: int, scale: int = 2, colour=TEXT,
               right: bool = False, centre: bool = False) -> int:
        """The pixel lettering, for names and headings. y is the middle of a capital letter."""
        image = self.art.word(text, scale, colour)
        left = x - image.get_width() if right else x - image.get_width() // 2 if centre else x
        self.surface.blit(image, (left, y - 7 * scale // 2))
        return image.get_width()

    def heading(self, text: str, x: int, y: int, width: int, colour=TEXT, centre: bool = False) -> int:
        """Pixel lettering where it can spell the title and fits; the reading font otherwise."""
        if self.art.can_write(text) and self.art.word(text, 2, colour).get_width() <= width:
            return self.pixels(text, x, y, 2, colour, centre=centre)
        return self.text(self.fit(text, width, BODY, True), x, y, BODY, colour, True, centre=centre)

    def heading_width(self, text: str) -> int:
        return self.art.word(text, 2, TEXT).get_width() if self.art.can_write(text) else self.width(text, BODY, True)

    def ribbon(self, x: int, y: int) -> None:
        """A bookmark, sticking out of the top of whatever is at y."""
        self.box((x - 2, y - 12, 14, 12), INK)
        self.box((x, y - 10, 10, 10), RIBBON)
        self.box((x, y - 10, 2, 10), blend(RIBBON, (255, 255, 255), 0.4))

    def name(self, x: int, y: int, centre: bool = False) -> int:
        """The logo, or plain lettering in a version without it."""
        logo = self.art.logo
        if not logo:
            return self.pixels(NAME, x, y, 3, TEXT, centre=centre)
        wide = logo.get_width() - SPILL
        self.surface.blit(logo, (x - wide // 2 if centre else x, y - logo.get_height() // 2))
        return wide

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
        pygame.draw.rect(self.surface, colour, rect, outline)

    def _shape(self, key: tuple, draw) -> pygame.Surface:
        """Anything with a gradient or a glow is drawn once and kept."""
        image = self._shapes.get(key)
        if image is None:
            image = self._shapes[key] = ready(draw(*key[1:]))
            if len(self._shapes) > 60:
                self._shapes.popitem(last=False)
        else:
            self._shapes.move_to_end(key)
        return image

    def panel(self, rect, top=PANEL_LIT, bottom=PANEL, edge=LINE) -> None:
        """A softly lit panel with stepped pixel corners."""
        x, y, wide, tall = rect
        self.surface.blit(self._shape(("panel", wide, tall, top, bottom, edge), _panel), (x, y))

    def glow(self, rect, colour=BLUE, strength: int = 90) -> None:
        x, y, wide, tall = rect
        self.surface.blit(self._shape(("glow", wide, tall, colour, strength), _glow), (x - 16, y - 16))

    def shade(self, rect) -> None:
        """The shadow under something."""
        x, y, wide, tall = rect
        self.surface.blit(self._shape(("shade", wide, tall), _shade), (x, y))

    def halo(self, x: int, y: int, wide: int, tall: int, colour=BLUE, strength: int = 70) -> None:
        """A round pool of light, centred on a point."""
        image = self._shape(("halo", wide, tall, colour, strength), _halo)
        self.surface.blit(image, (x - wide // 2, y - tall // 2))

    def stage(self, top: int, ground: int, bottom: int) -> None:
        """Light on the backdrop, and a polished floor. Ready mixed, because covers move over it."""
        self.surface.blit(self._shape(("stage", top, ground, bottom), _stage), (0, top))

    def icon(self, name: str, x: int, y: int, scale: int = 2) -> None:
        self.surface.blit(self.art.icon(name, scale), (x, y))

    def pill(self, text: str, right: int, y: int, icon: str = "") -> int:
        """A small label over a page. Returns its left edge."""
        wide = self.art.word(text, 2, TEXT).get_width() + 26 + (22 if icon else 0)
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
        wide = self.art.word(text, 2, TEXT).get_width() + 74
        self.glow((x - wide // 2, y - 24, wide, 48))
        self.panel((x - wide // 2, y - 24, wide, 48), CHOSEN_LIT, CHOSEN, LAVENDER)
        self.spinner(x - wide // 2 + 28, y, step)
        self.pixels(text, x - wide // 2 + 54, y, 2, TEXT)

    # Furniture ----------------------------------------------------------------------

    def backdrop(self, quiet: bool = True) -> None:
        """Every screen starts here. quiet is for screens full of words: the same stars, further away."""
        self.cast = None
        self.surface.blit(self._shape(("backdrop", quiet, self.wide, self.tall), _backdrop), (0, 0))

    def wall(self) -> None:
        """Or here, when there are covers standing in front of it."""
        self.cast = None
        self.surface.blit(self._shape(("wall",), _wall), (0, 0))

    def al(self, move: str, x: int, y: int, scale: int, seated: bool = False) -> int:
        """Put AL on this screen, with x his centre line and y the ground under his shoes, or the ledge
        he is sitting on. Returns his left edge, or the edge of the screen if he has been asked to stay away."""
        if not self.present:
            return self.wide - 2
        self.cast = (move, x - 22 * scale, y - (SEAT if seated else 38) * scale, scale)
        return self.cast[1]

    def standing(self, move: str, line: str, ground: int = 272) -> None:
        """AL at his largest, for the moments when there is nothing else to look at."""
        middle = self.wide // 2
        self.halo(middle, ground - 102, 420, 300)
        if not self.present:                    # a booklet with nobody in it
            self.icon("missing" if move == "offended" else "manual", middle - 64, ground - 124, 8)
        self.al(move, middle, ground, 5)
        self.box((middle - 120, ground, 240, 2), LAVENDER)
        self.box((middle - 120, ground + 2, 240, 4), LINE)
        if line:
            edge = 20 if self.turned else 60
            self.bubble(line, (edge, 20, self.wide - 2 * edge, 56 if self.turned else 36), "down", BODY)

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
            self.bubble(line, (12, (self.head + 26 - tall) // 2, self.talk + 24, tall), "right")

    def key(self, label: str) -> int:
        return max(26, self.art.word(label, 2, INK).get_width() + 14)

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
        x, middle = 14, top + (20 if lines else 21)
        for button, label in hints:
            if lines and x > 14 and x + self.key(button) + 7 + self.width(label, SMALL) > self.wide - 14:
                x, middle = 14, middle + 32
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
        self.heading(title, self.wide // 2, top, self.wide - 40, centre=True)
        for line in self.wrap(body, self.wide - (60 if self.turned else 140)):
            top += 26
            self.text(line, self.wide // 2, top + 12, BODY, DIM, centre=True)


def _squeeze(text: str, keep: int) -> str:
    tail = keep // 2
    return text[:keep - tail] + "\u2026" + (text[-tail:] if tail else "")


# Pictures drawn once -----------------------------------------------------------------------------

def _night(top: tuple, bottom: tuple, wide: int, tall: int) -> pygame.Surface:
    image = pygame.Surface((wide, tall))
    for y in range(0, tall, 4):                 # bands, so the gradient looks drawn rather than smooth
        image.fill(blend(top, bottom, y / tall), (0, y, wide, 4))
    return image


def _wall() -> pygame.Surface:
    """Midnight, with a few pixel stars."""
    image, stars = _night(WALL, WAINSCOT, WIDTH, HEIGHT), random.Random(86)
    for _ in range(46):
        x, y = stars.randrange(0, WIDTH, 2), stars.randrange(0, HEIGHT - FOOTER, 2)
        image.fill(stars.choice(((54, 40, 96), (60, 52, 116), (66, 74, 140))), (x, y, 2, 2))
    return image


def _backdrop(quiet: bool, wide: int, tall: int) -> pygame.Surface:
    """A deep blue night turning purple, with stars at three distances and a faint drift of light."""
    image = _night(NIGHT, DUSK, wide, tall)
    stars = random.Random(86)
    drift = pygame.Surface((40, 30), pygame.SRCALPHA)
    for x in range(40):
        for y in range(30):                     # a band of haze from the bottom left to the top right
            away = abs(y - (24 - x * 0.5)) / 9
            drift.set_at((x, y), (104, 84, 214, round(46 * max(0.0, 1 - away) * stars.uniform(0.55, 1))))
    image.blit(pygame.transform.smoothscale(drift, (wide, tall)), (0, 0))
    for count, size, colours in ((110, 2, ((84, 78, 158), (96, 84, 176))), (52, 2, ((146, 144, 226), (176, 150, 232))),
                                 (15, 4, ((206, 214, 255), (236, 214, 255)))):
        for _ in range(count):
            # Only the faintest are ever behind the words above the footer.
            x, y = stars.randrange(0, wide, 2), stars.randrange(0, tall - FOOTER - (0 if count > 99 else 44), 2)
            colour = stars.choice(colours)
            if quiet and count < 99:
                image.fill(blend(colour, DUSK, 0.7), (x, y, 2, 2))
            elif size == 2:
                image.fill(colour, (x, y, 2, 2))
            else:                               # the nearest ones twinkle
                image.fill(blend(colour, DUSK, 0.55), (x - 2, y, 6, 2))
                image.fill(blend(colour, DUSK, 0.55), (x, y - 2, 2, 6))
                image.fill(colour, (x, y, 2, 2))
    return image


def _panel(wide: int, tall: int, top: tuple, bottom: tuple, edge: tuple) -> pygame.Surface:
    image = pygame.Surface((wide, tall), pygame.SRCALPHA)

    def row(y: int, height: int) -> int:        # how far the corner steps in on this row
        near = min(y, height - 1 - y)
        return 4 if near < 2 else 2 if near < 4 else 0
    for y in range(tall):
        inset = row(y, tall)
        image.fill(edge, (inset, y, wide - 2 * inset, 1))
    for y in range(tall - 4):
        inset = row(y, tall - 4)
        colour = blend(top, bottom, y / max(1, tall - 5))
        if y < 2:
            colour = blend(colour, edge, 0.35)  # light catching the upper lip
        image.fill(colour, (2 + inset, y + 2, wide - 4 - 2 * inset, 1))
    return image


def _stage(top: int, ground: int, bottom: int) -> pygame.Surface:
    image = _backdrop(False, WIDTH, HEIGHT).subsurface((0, top, WIDTH, bottom - top)).copy()
    image.blit(_halo(460, 330, BLUE, 46), (WIDTH // 2 - 230, ground - top - 290))
    image.fill(FLOOR, (0, ground - top, WIDTH, bottom - ground))
    image.fill(LINE, (0, ground - top, WIDTH, 2))
    return image


def _glow(wide: int, tall: int, colour: tuple, strength: int) -> pygame.Surface:
    small = pygame.Surface(((wide + 32) // 4, (tall + 32) // 4), pygame.SRCALPHA)
    small.fill((*colour, 0))
    pygame.draw.rect(small, (*colour, strength), (3, 3, small.get_width() - 6, small.get_height() - 6),
                     border_radius=3)
    soft = pygame.transform.smoothscale(small, (max(1, small.get_width() // 2), max(1, small.get_height() // 2)))
    return pygame.transform.smoothscale(soft, (wide + 32, tall + 32))


def _shade(wide: int, tall: int) -> pygame.Surface:
    image = pygame.Surface((wide, tall), pygame.SRCALPHA)
    for y in range(0, tall, 2):
        image.fill((6, 3, 16, round(120 * (1 - y / tall))), (0, y, wide, 2))
    return image


def _halo(wide: int, tall: int, colour: tuple, strength: int) -> pygame.Surface:
    small = pygame.Surface((32, 32), pygame.SRCALPHA)
    for x in range(32):
        for y in range(32):
            away = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5 / 15.5
            small.set_at((x, y), (*colour, round(strength * max(0.0, 1 - away) ** 1.6)))
    return pygame.transform.smoothscale(small, (wide, tall))

