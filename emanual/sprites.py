# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Loads the pixel art and works out which picture of AL to show. Always scaled in whole steps."""

from __future__ import annotations

import json
import math
import os
from functools import lru_cache

import pygame

from .al import CHARACTER

ART = os.path.join(os.path.dirname(__file__), "art")
SPACE = 3                               # width of a space in the pixel lettering


class Art:
    def __init__(self) -> None:
        with open(os.path.join(ART, "index.json"), "rb") as handle:
            self.index = json.load(handle)
        self._sheets = {name: pygame.image.load(os.path.join(ART, f"{name}.png")) for name in ("icons", "letters")}
        # AL and the logo have a folder and a licence of their own. Everything has to work without them.
        self.moves: dict[str, list] = {}
        self.logo: pygame.Surface | None = None
        him, picture, logo = (os.path.join(CHARACTER, name) for name in ("al.json", "al.png", "logo.png"))
        if os.path.exists(him) and os.path.exists(picture):
            with open(him, "rb") as handle:
                self.index["al"] = json.load(handle)
            self._sheets["al"] = pygame.image.load(picture)
            self.moves = self.index["al"]["moves"]
        if os.path.exists(logo):
            self.logo = pygame.image.load(logo)
        self._letters: dict[str, pygame.Surface] = {}
        wide, tall = self.index["letters"]["size"]
        for place, letter in enumerate(self.index["letters"]["order"]):
            cell = self._sheets["letters"].subsurface((place * wide, 0, wide, tall))
            self._letters[letter] = cell.subsurface((0, 0, cell.get_bounding_rect().right, tall))
        self.picture = lru_cache(maxsize=96)(self._picture)
        self.word = lru_cache(maxsize=96)(self._word)
        self.sign = lru_cache(maxsize=2)(self._sign)

    def _sign(self, scale: float) -> pygame.Surface:
        """The logo. It is drawn in squares of two pixels, so it stays sharp at one and a half as well."""
        return ready(pygame.transform.scale(self.logo, [round(side * scale) for side in self.logo.get_size()]))

    def _picture(self, sheet: str, number: int, scale: float) -> pygame.Surface:
        (wide, tall), columns = self.index[sheet]["size"], self.index[sheet]["columns"]
        cell = self._sheets[sheet].subsurface((number % columns * wide, number // columns * tall, wide, tall))
        return ready(enlarge(cell, scale))

    def icon(self, name: str, scale: float = 2) -> pygame.Surface:
        return self.picture("icons", self.index["icons"]["names"].index(name), scale)

    def can_write(self, text: str) -> bool:
        return all(letter == " " or letter in self._letters for letter in text)

    def _word(self, text: str, scale: int, colour: tuple) -> pygame.Surface:
        """Text in the family's own lettering. Capitals are 7 pixels tall, times the scale."""
        widths = [SPACE if c == " " else self._letters[c].get_width() for c in text]
        image = pygame.Surface((max(1, sum(widths) + len(text) - 1), self.index["letters"]["size"][1]),
                               pygame.SRCALPHA)
        x = 0
        for letter, wide in zip(text, widths):
            if letter != " ":
                image.blit(self._letters[letter], (x, 0))
            x += wide + 1
        image.fill((*colour, 255), special_flags=pygame.BLEND_RGBA_MULT)
        return ready(pygame.transform.scale_by(image, scale))


def enlarge(image: pygame.Surface, scale: float) -> pygame.Surface:
    """Every pixel becomes a sharp square. In between two sizes, only the edges of the squares are mixed."""
    if scale == 1:
        return image
    if scale == int(scale):
        return pygame.transform.scale_by(image, int(scale))
    size = round(image.get_width() * scale), round(image.get_height() * scale)
    return pygame.transform.smoothscale(pygame.transform.scale_by(image.convert_alpha(), math.ceil(scale) * 2), size)


def ready(image: pygame.Surface) -> pygame.Surface:
    """Match the display's own format, which makes drawing quicker."""
    if not pygame.display.get_surface():
        return image
    return image.convert_alpha() if image.get_flags() & pygame.SRCALPHA else image.convert()    # far quicker to draw


class Actor:
    """Plays AL's animations. A move can be performed once and then settle into another."""

    def __init__(self, moves: dict[str, list]):
        self.moves = moves
        self.still = False                  # reduced motion: hold the first picture
        self.name = ""
        self.started = 0
        self.once = ""

    def play(self, name: str, now: int) -> None:
        if name != self.name:
            self.name = name
            if not self.once:
                self.started = now

    def perform(self, move: str, now: int) -> None:
        if not self.still:
            self.once, self.started = move, now

    def look(self, now: int) -> tuple[int, int]:
        """(picture number, height off the ground) at this moment."""
        steps = self.moves[self.once or self.name]
        if self.still:
            return steps[0][0], steps[0][2]
        total = sum(step[1] for step in steps)
        passed = max(0, now - self.started)
        if self.once and passed >= total:
            self.once, self.started = "", now
            return self.look(now)
        passed %= total
        for picture, milliseconds, lift in steps:
            if passed < milliseconds:
                return picture, lift
            passed -= milliseconds
        return steps[-1][0], steps[-1][2]
