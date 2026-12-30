# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Works out which covers are really a front and a back, scanned together as one wide picture.

Only the small copies on the shelf are ever cut. The manual itself is read exactly as it was scanned.
A picture is left whole unless there is a reason not to: plenty of booklets really are wide."""

from __future__ import annotations

import math
import statistics

WIDE = 1.2                                      # booklets narrower than this are never two pages
ALIKE = 0.1                                     # a tenth more or less is the same shape
COMPARE = 3                                     # manuals needed to say what is usual for a system
ACROSS, DOWN = 160, 60                          # the size of the picture that seam() looks at


def shape(jpeg: bytes) -> float | None:
    """The width of a JPEG divided by its height, from the first few bytes of the file."""
    at = 2
    while at + 9 < len(jpeg) and jpeg[at] == 0xFF:
        if jpeg[at + 1] in (0xC0, 0xC1, 0xC2):
            tall, wide = int.from_bytes(jpeg[at + 5:at + 7], "big"), int.from_bytes(jpeg[at + 7:at + 9], "big")
            return wide / tall if wide and tall else None
        at += 2 + int.from_bytes(jpeg[at + 2:at + 4], "big")
    return None


def usual(shapes: list[float]) -> float | None:
    """What a booklet looks like on this system, if there are enough of them and they mostly agree."""
    if len(shapes) < COMPARE:
        return None
    middle = statistics.median(shapes)
    return middle if sum(_alike(one, middle) for one in shapes) * 2 > len(shapes) else None


def _alike(a: float, b: float) -> bool:
    return abs(math.log(a / b)) < ALIKE


def seam(pixels: bytes) -> float | None:
    """Where a fold runs from top to bottom through the middle of a picture, as a share of its width.
    pixels is ACROSS x DOWN, in RGB. A fold is a line that nothing much else in the picture matches."""
    def line(x: int) -> int:                    # how many rows change from one side of this column to the other
        rows = 0
        for start in range(0, len(pixels), ACROSS * 3):
            left, right = start + (x - 2) * 3, start + (x + 1) * 3
            rows += sum(abs(pixels[left + i] - pixels[right + i]) for i in range(3)) > 30
        return rows
    middle = {x: line(x) for x in range(round(ACROSS * 0.47), round(ACROSS * 0.53) + 1)}
    fold = max(middle, key=middle.get)
    if middle[fold] < DOWN * 0.7:
        return None
    rest = [x for x in range(8, ACROSS - 8) if not 0.45 < x / ACROSS < 0.55]
    rivals = sum(line(x) >= middle[fold] for x in rest)
    return fold / ACROSS if rivals <= len(rest) * 0.05 else None


def front(cover: float, usually: float | None, fold: float | None) -> float:
    """Where the front starts, as a share of the width. 0 leaves the picture whole."""
    half = cover / 2
    if cover < WIDE or not 0.5 <= half <= 1.45:
        return 0.0
    if fold or usually and _alike(half, usually) or cover >= 1.9:
        return fold or 0.5
    return 0.0
