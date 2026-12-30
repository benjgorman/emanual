# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""The covers: the first page of every manual, drawn once, kept in eManuAL's own folder, and loaded
in the background as the shelf goes by."""

from __future__ import annotations

import io
import math
import threading
from dataclasses import dataclass
from typing import Any

import pygame

from . import fold, pdf
from .library import Game
from .loader import Job, Loader
from .prefs import Prefs
from .ui import FLOOR

BUDGET = 24_000_000                             # bytes: a couple of hundred covers. More on a sharper screen
LONGEST, UNFOLDED = 420, 760                    # pixels along the longer side of a cover on the card
SMALL, TINY, FLOW, LARGE, MADE = "small", "tiny", "flow", "large", "made"
Room = tuple[int, int, int]                     # the most a cover has, across and down, and the side of a square one
MIRROR = 74 / 240                               # how much of a cover is reflected, if it is as tall as they come
TURN, AWAY = math.radians(62), 0.78             # how far the neighbours are turned, and how much smaller they are
GONE = (255, 0, 255)                            # where a turned cover isn't


def stand(size: tuple[int, int], room: Room) -> tuple[int, int]:
    """How big a cover is. Whatever its shape it takes up about the same area, as real booklets do."""
    most_wide, most_tall, square = room
    wide, tall = max(1, size[0]), max(1, size[1])
    scale = min((square * square / (wide * tall)) ** 0.5, most_wide / wide, most_tall / tall)
    return max(1, round(wide * scale)), max(1, round(tall * scale))


@dataclass
class Flow:
    """A cover with its reflection, facing us and turned away on either side. All of it is in real pixels."""
    size: tuple[int, int]                       # of the cover alone
    front: pygame.Surface
    left: pygame.Surface
    right: pygame.Surface
    top: int                                    # from the top of the turned ones to the ground


class Gallery:
    def __init__(self, prefs: Prefs):
        self._prefs = prefs
        self._shapes: dict[str, dict[str, float]] = {}      # system -> manual -> width / height
        self._fronts: dict[str, float] = {}     # manual -> where its front starts across the picture
        self._measuring = threading.Lock()
        self._measured = False
        self._games: list[Game] = []
        self._rooms: dict[str, Room] = {}
        self._zoom = 1.0
        self._loader = Loader(self._make, BUDGET, threads=2)

    @property
    def changes(self) -> int:
        return self._loader.changes

    @property
    def idle(self) -> bool:
        return self._loader.idle

    def fit(self, rooms: dict[str, Room], zoom: float) -> None:
        """How much room there is on this screen, and how many of its pixels there are to one of ours.
        Covers are made with all of them. Any from another screen are forgotten in time."""
        self._rooms, self._zoom = rooms, zoom
        self._loader.budget = round(BUDGET * zoom * zoom)

    def _key(self, size: str, game: Game) -> tuple:
        """Whoever makes it needs to know all of this, and it can change while they do."""
        return size, game, self._rooms.get(size), self._zoom

    def want(self, near: list[Game], chosen: Game | None = None, others: list[Game] = (), size: str = SMALL) -> None:
        """near are in front of us now or about to be, the nearest first. The rest only have their covers
        made, so that they are ready next time."""
        self._games = list(others) or self._games
        keys = [self._key(size, game) for game in near if game.manual]
        if chosen and chosen.manual:
            keys.insert(min(len(keys), 8), self._key(LARGE, chosen))
        if self._prefs.folder:
            keys += [self._key(MADE, game) for game in others if game.manual]
        self._loader.want(keys)

    def rest(self) -> None:
        """Someone is reading, so leave the processor to them."""
        self._loader.want([])

    def get(self, game: Game, size: str = SMALL) -> Any:
        """A picture, a Flow, or None until it is ready. The large one is the whole first page."""
        return self._loader.get(self._key(size, game))

    def ready(self, game: Game, size: str = SMALL) -> bool:
        """Whether there is a picture, or there is never going to be one."""
        return not game.manual or self._loader.ready(self._key(size, game))

    def front(self, game: Game) -> float:
        """Where the front starts across the first page. 0 when all of it is the front."""
        return self._fronts.get(game.key, 0.0)

    def close(self) -> None:
        self._loader.close()

    # In the background ---------------------------------------------------------------------------------

    def _make(self, key: tuple[str, Game, Room | None, float], job: Job) -> tuple[Any, int]:
        size, game, room, zoom = key
        self._measure()
        if size == MADE and self._prefs.has_cover(game.key, game.stamp):
            return True, 0
        data = self._prefs.cover(game.key, game.stamp)
        image = _open(data) if data else None
        if image is None:                       # not made yet, or damaged since
            image = self._draw(game, LONGEST, job)
            if image is None:
                return None, 0
        if size == MADE:
            return True, 0
        if size != LARGE:
            starts = self._front(game, image)
            if starts and image.get_width() < UNFOLDED and size == FLOW:       # half of it is not many pixels
                image = self._draw(game, UNFOLDED, job) or image
            left = round(image.get_width() * starts)
            image = image.subsurface((left, 0, image.get_width() - left, image.get_height()))
            image = pygame.transform.smoothscale(image, [round(side * zoom) for side in stand(image.get_size(), room)])
        if size == FLOW:
            flow = _flow(image, round(room[1] * MIRROR * zoom), round(2 * zoom))
            return flow, 4 * sum(one.get_width() * one.get_height() for one in (flow.front, flow.left, flow.right))
        image = _surface(image.get_size(), image)
        return image, 4 * image.get_width() * image.get_height()

    def _draw(self, game: Game, longest: int, job: Job) -> pygame.Surface | None:
        data = pdf.cover(game.manual, longest, job)
        image = _open(data) if data else None
        if image:
            self._prefs.keep_cover(game.key, game.stamp, data)
            self._shapes.setdefault(game.system, {})[game.key] = image.get_width() / image.get_height()
        return image

    def _measure(self) -> None:
        """The shapes of the covers there are already, so that every new one has something to compare with."""
        with self._measuring:
            if self._measured or not self._games:
                return
            self._measured = True
            for game in self._games:
                shape = game.manual and self._prefs.cover_shape(game.key, game.stamp)
                if shape:
                    self._shapes.setdefault(game.system, {})[game.key] = shape

    def _front(self, game: Game, image: pygame.Surface) -> float:
        if game.key not in self._fronts:
            shape = image.get_width() / image.get_height()
            starts = 0.0
            if shape >= fold.WIDE:
                others = [one for key, one in list(self._shapes.get(game.system, {}).items()) if key != game.key]
                small = pygame.transform.smoothscale(image, (fold.ACROSS, fold.DOWN))
                starts = fold.front(shape, fold.usual(others), fold.seam(pygame.image.tobytes(small, "RGB")))
            self._fronts[game.key] = starts
        return self._fronts[game.key]


def _open(data: bytes) -> pygame.Surface | None:
    try:
        image = pygame.image.load(io.BytesIO(data), "cover.jpg")
        return image if image.get_bitsize() >= 24 else image.convert(24)        # or it can't be resized smoothly
    except pygame.error:
        return None


def _surface(size: tuple[int, int], image: pygame.Surface) -> pygame.Surface:
    """A picture with this one in its top corner, in the format of the screen, which is the quickest to draw."""
    surface = pygame.Surface(size, 0, pygame.display.get_surface() or image)
    surface.blit(image, (0, 0))
    return surface


def _flow(cover: pygame.Surface, mirror: int, unit: int) -> Flow:
    wide, tall = cover.get_size()
    mirror = min(mirror, tall)
    front = _surface((wide, tall + mirror), cover)
    front.blit(pygame.transform.flip(cover, False, True), (0, tall))
    fade = pygame.Surface((wide, unit), pygame.SRCALPHA)
    for y in range(0, mirror, unit):            # fainter with every row, and gone at the bottom
        fade.fill((*FLOOR, min(255, 150 + round(115 * y / mirror))))
        front.blit(fade, (0, tall + y))
    left, top = turned(front, tall, -1.0, 1)
    right, _ = turned(front, tall, 1.0, 1)
    return Flow((wide, tall), front, left, right, top)


def turned(front: pygame.Surface, ground: int, turn: float, step: int) -> tuple[pygame.Surface, int]:
    """A cover turned away from us, in perspective, one narrow strip at a time. turn runs from -1 on the
    left to 1 on the right. Returns the picture and where the ground is in it."""
    if turn > 0:                                # the left-hand side of the mirror image, seen in a mirror
        picture, base = turned(pygame.transform.flip(front, True, False), ground, -turn, step)
        picture.set_colorkey(None)
        picture = pygame.transform.flip(picture, True, False)
        picture.set_colorkey(GONE, pygame.RLEACCEL if step == 1 else 0)
        return picture, base
    wide, high = front.get_size()
    near, angle = wide * 2.4, TURN * abs(turn)
    small, across, deep = 1 - (1 - AWAY) * abs(turn), math.cos(angle), math.sin(angle)

    def flat(x: float) -> float:                # where a point of the cover is seen, from its middle
        return small * x * across * near / (near + x * deep)
    first, last = flat(-wide / 2), flat(wide / 2)
    size = max(2, math.ceil(last - first))
    tallest = small * near / (near - wide / 2 * deep)
    picture = pygame.Surface((size, math.ceil(high * tallest)), 0, front)
    picture.fill(GONE)
    base = round(ground * tallest)
    scale = pygame.transform.smoothscale if step == 1 else pygame.transform.scale
    before = 0
    for x in range(0, size, step):
        seen = (first + min(size, x + step)) / small
        point = seen * near / (across * near - seen * deep)
        before = min(before, wide - 1)
        after = max(before + 1, min(wide, round(point + wide / 2)))
        share = small * near / (near + ((before + after) / 2 - wide / 2) * deep)
        strip = scale(front.subsurface((before, 0, after - before, high)),
                      (min(step, size - x), max(1, round(high * share))))
        picture.blit(strip, (x, base - round(ground * share)))
        before = after
    picture.set_colorkey(GONE, pygame.RLEACCEL if step == 1 else 0)
    return picture, base

