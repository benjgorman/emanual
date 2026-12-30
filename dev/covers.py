# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Paints covers for manuals that never existed, in the shapes and spirit of ones that did.

Everything is drawn from scratch, twice as large as needed and then scaled down to smooth the edges.
"""

from __future__ import annotations

import math
import os
import random
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame

FONTS = Path(__file__).resolve().parent.parent / "emanual" / "fonts"
SHAPES = {"psx": 1.0, "novadisc": 1.0, "gb": 1.0, "gamegear": 1.04, "gba": 1.24, "snes": 0.72, "megadrive": 0.7, "nes": 0.75,
          "n64": 0.68}                          # width for a height of one

# dark, main, second, light, spark
PALETTES = [
    ((24, 18, 58), (226, 84, 72), (250, 166, 74), (255, 236, 196), (255, 214, 92)),
    ((14, 34, 66), (32, 120, 176), (92, 200, 206), (232, 248, 240), (255, 196, 84)),
    ((38, 14, 52), (152, 48, 140), (244, 104, 142), (255, 226, 214), (120, 226, 230)),
    ((12, 44, 44), (24, 128, 100), (150, 196, 88), (250, 244, 206), (244, 122, 70)),
    ((44, 20, 24), (176, 44, 44), (232, 122, 58), (252, 232, 200), (250, 206, 96)),
    ((22, 22, 34), (70, 76, 120), (160, 150, 206), (244, 238, 252), (255, 128, 128)),
    ((52, 30, 16), (196, 122, 44), (238, 188, 92), (255, 246, 220), (72, 158, 168)),
    ((10, 20, 40), (18, 70, 132), (232, 72, 84), (246, 246, 246), (250, 214, 74)),
]


def palette(name: str) -> tuple:
    return PALETTES[sum(map(ord, name)) % len(PALETTES)]


def blend(a: tuple, b: tuple, share: float) -> tuple:
    return tuple(round(x + (y - x) * share) for x, y in zip(a, b))


class Painting:
    def __init__(self, wide: int, tall: int, colours: tuple, seed: int):
        self.image = pygame.Surface((wide, tall))
        self.wide, self.tall, self.rnd = wide, tall, random.Random(seed)
        self.dark, self.main, self.second, self.light, self.spark = colours

    def sky(self, top: tuple, bottom: tuple, end: float = 1.0) -> None:
        for y in range(self.tall):
            self.image.fill(blend(top, bottom, min(1.0, y / self.tall / end)), (0, y, self.wide, 1))

    def stars(self, count: int, end: float = 0.6) -> None:
        for _ in range(count):
            size = self.rnd.choice((2, 3, 3, 5))
            pygame.draw.circle(self.image, self.light, (self.rnd.randrange(self.wide),
                                                       self.rnd.randrange(round(self.tall * end))), size)

    def circle(self, x: float, y: float, size: float, colour: tuple) -> None:
        pygame.draw.circle(self.image, colour, (round(x * self.wide), round(y * self.tall)), round(size * self.wide))

    def shape(self, colour: tuple, *points: tuple[float, float]) -> None:
        pygame.draw.polygon(self.image, colour, [(x * self.wide, y * self.tall) for x, y in points])

    def ridge(self, y: float, rough: float, colour: tuple, points: int = 9) -> None:
        tops = [(i / (points - 1), y + self.rnd.uniform(-rough, rough)) for i in range(points)]
        self.shape(colour, (0, 1), *tops, (1, 1))

    # Scenes ---------------------------------------------------------------------------------------------

    def lighthouse(self) -> None:
        self.sky(self.dark, self.main, 0.9)
        self.stars(90)
        x = self.rnd.uniform(0.3, 0.7)
        beam = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
        for way in (-1, 1):
            pygame.draw.polygon(beam, (*self.spark, 110), [
                (x * self.wide, 0.42 * self.tall), ((x + way * 1.2) * self.wide, 0.3 * self.tall),
                ((x + way * 1.2) * self.wide, 0.52 * self.tall)])
        self.image.blit(beam, (0, 0))
        self.ridge(0.86, 0.02, blend(self.dark, self.main, 0.3))
        self.shape(self.light, (x - 0.045, 0.45), (x + 0.045, 0.45), (x + 0.075, 0.9), (x - 0.075, 0.9))
        for y in (0.52, 0.66, 0.8):
            self.shape(self.second, (x - 0.055, y), (x + 0.055, y), (x + 0.06, y + 0.06), (x - 0.06, y + 0.06))
        self.shape(self.dark, (x - 0.07, 0.45), (x + 0.07, 0.45), (x + 0.05, 0.38), (x, 0.34), (x - 0.05, 0.38))
        self.circle(x, 0.42, 0.035, self.spark)
        self.ridge(0.93, 0.015, self.dark)

    def sunset(self) -> None:
        self.sky(self.dark, self.second, 0.62)
        self.stars(50, 0.3)
        horizon, size = 0.64, 0.3
        self.circle(0.5, horizon - 0.08, size, self.spark)
        for band in range(6):
            y = horizon - 0.12 + band * 0.045
            self.image.fill(blend(self.dark, self.second, min(1, y / 0.62)),
                            (0, y * self.tall, self.wide, self.tall * (0.006 + band * 0.004)))
        self.image.fill(self.dark, (0, horizon * self.tall, self.wide, self.tall))
        for i in range(-12, 13):
            pygame.draw.line(self.image, self.main, ((0.5 + i * 0.03) * self.wide, horizon * self.tall),
                             ((0.5 + i * 0.26) * self.wide, self.tall), 5)
        for i in range(9):
            y = horizon + 0.36 * (i / 8) ** 2
            pygame.draw.line(self.image, self.main, (0, y * self.tall), (self.wide, y * self.tall), 5)

    def mountains(self) -> None:
        self.sky(blend(self.dark, self.main, 0.5), self.light, 0.75)
        self.circle(self.rnd.uniform(0.25, 0.75), 0.42, 0.16, blend(self.light, (255, 255, 255), 0.5))
        for step in range(5):
            self.ridge(0.52 + step * 0.1, 0.07 - step * 0.008, blend(self.second, self.dark, step / 4), 7 + step * 2)

    def planet(self) -> None:
        self.sky(self.dark, blend(self.dark, self.main, 0.4))
        self.stars(160, 1.0)
        x, y, size = self.rnd.uniform(0.4, 0.6), 0.6, 0.27
        ring = pygame.Rect(0, 0, round(self.wide * 0.98), round(self.wide * 0.24))
        ring.center = round(x * self.wide), round(y * self.tall)
        pygame.draw.ellipse(self.image, self.spark, ring, 16)
        self.circle(x, y, size, self.main)
        for band, share in ((0.1, 0.35), (0.02, 0.7), (-0.09, 0.2)):
            half = math.sqrt(max(0, size ** 2 - band ** 2)) * self.wide
            at = y * self.tall + band * self.wide
            pygame.draw.line(self.image, blend(self.main, self.second, share), (x * self.wide - half, at),
                             (x * self.wide + half, at), round(self.wide * 0.05))
        front = ring.copy()
        self.image.set_clip((0, ring.centery, self.wide, self.tall))
        pygame.draw.ellipse(self.image, self.spark, front, 16)
        self.image.set_clip(None)
        self.shape(self.light, (0.12, 0.3), (0.3, 0.24), (0.16, 0.34), (0.15, 0.4))

    def racer(self) -> None:
        self.image.fill(self.main)
        for i in range(9):
            colour = (self.second, self.spark, self.light, self.dark)[i % 4]
            y = 0.42 + i * 0.065
            self.shape(colour, (-0.1, y + 0.12), (1.1, y - 0.12), (1.1, y - 0.085), (-0.1, y + 0.155))
        y = 0.66
        self.shape(self.dark, (0.08, y + 0.1), (0.94, y + 0.1), (0.9, y + 0.02), (0.66, y - 0.01), (0.52, y - 0.09),
                   (0.3, y - 0.09), (0.2, y), (0.08, y + 0.02))
        self.shape(self.light, (0.33, y - 0.07), (0.5, y - 0.07), (0.6, y - 0.005), (0.27, y - 0.005))
        for x in (0.26, 0.75):
            self.circle(x, y + 0.1, 0.085, self.dark), self.circle(x, y + 0.1, 0.045, self.light)
        for i in range(12):
            for j in range(2):
                if (i + j) % 2:
                    self.image.fill(self.light, (i * self.wide / 12, (0.92 + j * 0.04) * self.tall, self.wide / 12,
                                                 self.tall * 0.04))

    def castle(self) -> None:
        self.sky(self.second, self.light, 0.9)
        self.circle(0.5, 0.56, 0.36, blend(self.light, self.spark, 0.5))
        for x, wide, top in ((0.5, 0.2, 0.42), (0.3, 0.12, 0.54), (0.7, 0.12, 0.5), (0.18, 0.09, 0.64), (0.82, 0.09, 0.62)):
            self.shape(self.dark, (x - wide / 2, 1), (x - wide / 2, top), (x + wide / 2, top), (x + wide / 2, 1))
            self.shape(self.main, (x - wide * 0.7, top), (x, top - wide * 0.9), (x + wide * 0.7, top))
            self.shape(self.spark, (x - 0.012, top + 0.06), (x + 0.012, top + 0.06), (x + 0.012, top + 0.1), (x - 0.012, top + 0.1))
        self.ridge(0.86, 0.03, blend(self.dark, self.main, 0.35))
        for _ in range(9):
            x, y = self.rnd.random(), self.rnd.uniform(0.84, 0.97)
            for part in range(4):
                self.circle(x + part * 0.05, y + self.rnd.uniform(-0.01, 0.01), 0.05, blend(self.light, self.second, 0.2))

    def sea(self) -> None:
        self.sky(self.spark, self.light, 0.55)
        self.circle(self.rnd.uniform(0.2, 0.8), 0.4, 0.13, self.second)
        x = 0.52
        self.shape(self.dark, (x - 0.26, 0.64), (x + 0.28, 0.62), (x + 0.2, 0.76), (x - 0.18, 0.76))
        self.shape(self.dark, (x - 0.01, 0.34), (x + 0.01, 0.34), (x + 0.01, 0.66), (x - 0.01, 0.66))
        self.shape(self.main, (x + 0.02, 0.36), (x + 0.24, 0.59), (x + 0.02, 0.61))
        self.shape(blend(self.main, self.light, 0.3), (x - 0.02, 0.4), (x - 0.2, 0.6), (x - 0.02, 0.61))
        for row in range(5):
            colour = blend(self.main, self.dark, row / 5)
            y = 0.72 + row * 0.06
            for i in range(-1, 8):
                self.circle(i / 6 + (row % 2) / 12, y + 0.07, 0.1, colour)
            self.image.fill(colour, (0, (y + 0.08) * self.tall, self.wide, self.tall))

    def shapes(self) -> None:
        self.image.fill(self.light)
        for i in range(8):
            for j in range(round(8 * self.tall / self.wide)):
                self.circle((i + 0.5) / 8, (j + 0.5) / 8 * self.wide / self.tall, 0.008, self.dark)
        colours = [self.main, self.second, self.spark, self.dark]
        for i in range(9):
            x, y, size = self.rnd.random(), self.rnd.uniform(0.34, 0.95), self.rnd.uniform(0.08, 0.2)
            colour, high = colours[i % 4], size * self.wide / self.tall
            kind = i % 3
            if kind == 0:
                self.circle(x, y, size, colour), self.circle(x, y, size * 0.55, self.light)
            elif kind == 1:
                self.shape(colour, (x - size, y + high), (x, y - high), (x + size, y + high))
            else:
                points = [(x - size + k * size / 3, y + (high / 4 if k % 2 else -high / 4)) for k in range(7)]
                pygame.draw.lines(self.image, colour, False, [(a * self.wide, b * self.tall) for a, b in points], 26)

    def burst(self) -> None:
        self.image.fill(self.main)
        x, y = 0.5, 0.62
        for i in range(0, 360, 20):
            a, b = math.radians(i), math.radians(i + 10)
            self.shape(self.second, (x, y), (x + 2 * math.cos(a), y + 2 * math.sin(a)), (x + 2 * math.cos(b), y + 2 * math.sin(b)))
        self.circle(x, y, 0.27, self.dark), self.circle(x, y, 0.235, self.light)
        for way in (-1, 1):
            self.shape(self.main, (x, y - 0.08), (x + way * 0.2, y - 0.13), (x + way * 0.15, y), (x + way * 0.05, y + 0.05),
                       (x, y + 0.13))
        self.shape(self.spark, (x - 0.03, y - 0.09), (x + 0.03, y - 0.09), (x, y - 0.02))

    def orchard(self) -> None:
        self.sky(self.light, blend(self.light, self.second, 0.6))
        self.ridge(0.72, 0.03, blend(self.second, self.dark, 0.2))
        for x, y, size in ((0.2, 0.62, 0.13), (0.8, 0.6, 0.14), (0.5, 0.56, 0.2)):
            self.shape(self.dark, (x - 0.02, y), (x + 0.02, y), (x + 0.03, y + 0.28), (x - 0.03, y + 0.28))
            for i in range(12):                 # a tree that is also a cog
                a = math.radians(i * 30)
                self.circle(x + size * math.cos(a), y + size * math.sin(a) * self.wide / self.tall, size * 0.2, self.main)
            self.circle(x, y, size, self.main), self.circle(x, y, size * 0.3, self.light)
            for i in range(5):
                a = math.radians(i * 72 + 18)
                self.circle(x + size * 0.62 * math.cos(a), y + size * 0.62 * math.sin(a) * self.wide / self.tall,
                            size * 0.13, self.spark)
        self.ridge(0.9, 0.015, self.dark)


SCENES = ("sunset", "castle", "planet", "racer", "mountains", "shapes", "sea", "burst", "orchard", "lighthouse")


def shape(system: str) -> tuple[int, int]:
    """The page of an invented manual in points. The area is always about the same."""
    ratio = SHAPES.get(system, 0.72)
    wide = (396 * 612 * ratio) ** 0.5
    return round(wide), round(wide / ratio)


def paint(name: str, size: tuple[int, int], scene: str = "", seed: int | None = None,
          lettering: bool = True) -> pygame.Surface:
    pygame.font.init()
    seed = sum(map(ord, name)) * 7 if seed is None else seed
    art = Painting(size[0] * 2, size[1] * 2, palette(name), seed)
    getattr(art, scene or SCENES[seed % len(SCENES)])()
    if lettering:
        _letter(art, name, seed)
    return pygame.transform.smoothscale(art.image, size)


def _letter(art: Painting, name: str, seed: int) -> None:
    """The title, thick and proud across the top, the way they used to be."""
    words, lines = name.upper().replace(" - ", " ").split(), []
    longest = max(len(max(words, key=len)), 9 if art.wide < art.tall else 13)
    for word in words:
        if lines and len(lines[-1]) + 1 + len(word) <= longest:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    lines = lines[:4]
    size = round(min(art.wide * 1.22 / max(map(len, lines)), art.tall * 0.3 / len(lines) / 0.95))
    font = pygame.font.Font(str(FONTS / "DejaVuSans-Bold.ttf"), size)
    block = pygame.Surface((art.wide * 2, round(size * 1.05 * len(lines)) + 60), pygame.SRCALPHA)
    pale = sum(art.image.get_at((art.wide // 2, art.tall // 8))[:3]) > 420
    face, back = (art.dark, art.light) if pale and seed % 2 else (art.light, art.dark)
    for number, line in enumerate(lines):
        solid, depth = font.render(line, True, back), max(4, size // 14)
        x, y = (block.get_width() - solid.get_width()) // 2, round(number * size * 1.02) + 10
        for step in range(depth * 2):           # a solid edge behind each letter
            block.blit(solid, (x + step // 2, y + step))
        for dx, dy in ((-6, 0), (6, 0), (0, -6), (0, 6), (-4, -4), (4, -4)):
            block.blit(solid, (x + dx, y + dy))
        block.blit(font.render(line, True, face), (x, y))
    box = block.get_bounding_rect()
    block = block.subsurface(box)
    room = round(art.wide * 0.9)
    if block.get_width() > room:
        block = pygame.transform.smoothscale(block, (room, round(block.get_height() * max(0.8, room / block.get_width()))))
    if seed % 3 == 1:
        block = pygame.transform.rotozoom(block, 4, 0.97)
    art.image.blit(block, ((art.wide - block.get_width()) // 2, round(art.tall * 0.055)))
    small = pygame.font.Font(str(FONTS / "DejaVuSans-Bold.ttf"), round(art.wide * 0.034))
    label = small.render("INSTRUCTION BOOKLET", True, art.dark)
    strip = label.get_width() + 60, label.get_height() + 22
    at = (art.wide - strip[0]) // 2 if seed % 2 else round(art.wide * 0.06), round(art.tall * 0.94) - strip[1]
    art.image.fill(art.spark, (*at, *strip))
    art.image.blit(label, (at[0] + 30, at[1] + 11))
