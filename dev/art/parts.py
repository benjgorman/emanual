# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""What a character is made with: parts on a small grid, outlined, stacked and baked into one sheet.

The scripts that draw AL use this, and they are not published. It is here for anyone who would like to
draw somebody else to look after their own version. See CONTRIBUTING.md.
"""

from __future__ import annotations

import json
from pathlib import Path

import pygame

W, H = 44, 40                           # one picture. The feet stand on row 38, and a seat rests on row 29
COLUMNS = 10
OUTLINE = (28, 34, 92)


def sheet() -> pygame.Surface:
    return pygame.Surface((W, H), pygame.SRCALPHA)


def outlined(part: pygame.Surface, colour=OUTLINE) -> pygame.Surface:
    wide, tall = part.get_size()
    done = pygame.Surface((wide, tall), pygame.SRCALPHA)
    solid = pygame.mask.from_surface(part, 1)
    for x in range(wide):
        for y in range(tall):
            if not solid.get_at((x, y)) and any(
                    0 <= a < wide and 0 <= b < tall and solid.get_at((a, b))
                    for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                done.set_at((x, y), colour)
    done.blit(part, (0, 0))
    return done


def stamp(part: pygame.Surface, rows: str, x: int, y: int, colours: dict) -> None:
    for dy, row in enumerate(rows.split()):
        for dx, key in enumerate(row):
            if key != "." and 0 <= x + dx < W and 0 <= y + dy < H:
                part.set_at((x + dx, y + dy), colours[key])


def compose(*layers: pygame.Surface) -> pygame.Surface:
    frame = sheet()
    for layer in layers:
        frame.blit(layer, (0, 0))
    return frame


def shifted(layer: pygame.Surface, dx: int, dy: int) -> pygame.Surface:
    moved = sheet()
    moved.blit(layer, (dx, dy))
    return moved


def grid(pictures: list[pygame.Surface]) -> pygame.Surface:
    wide, tall = pictures[0].get_size()
    whole = pygame.Surface((wide * COLUMNS, tall * -(-len(pictures) // COLUMNS)), pygame.SRCALPHA)
    for index, picture in enumerate(pictures):
        whole.blit(picture, (index % COLUMNS * wide, index // COLUMNS * tall))
    return whole


def bake(animations: dict[str, list[tuple[pygame.Surface, int, int]]], folder: Path, **about: str) -> int:
    """Save every different picture once, with the order and timing of the moves. Each move is a list of
    (picture, milliseconds, height off the ground). Returns how many pictures there are."""
    frames, seen, moves = [], {}, {}
    for name, steps in animations.items():
        moves[name] = []
        for picture, milliseconds, lift in steps:
            key = pygame.image.tobytes(picture, "RGBA")
            if key not in seen:
                seen[key] = len(frames)
                frames.append(picture)
            moves[name].append([seen[key], milliseconds, lift])
    folder.mkdir(exist_ok=True)
    pygame.image.save(grid(frames), folder / "al.png")
    index = {**about, "size": [W, H], "columns": COLUMNS, "moves": moves}
    (folder / "al.json").write_text(json.dumps(index, separators=(",", ":")) + "\n")
    return len(frames)
