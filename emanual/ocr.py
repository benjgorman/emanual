# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Reads the words in the picture of a page, for the manuals that are nothing but pictures.

Poppler draws the page, and the small copy of Tesseract in tesseract/ reads it. The picture goes from
one to the other through memory, so nothing is unpacked onto the card.
"""

from __future__ import annotations

import os

from . import pdf
from .loader import Job

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tesseract")
PROGRAMS = (os.path.join(FOLDER, "tesseract"), "tesseract")     # ours, or a computer's own when developing
SHARP = 2_000_000                               # pixels for each page of paper: about 200 to the inch
SHEET = 0.75                                    # the shape of one page of paper. Wider ones hold several
PATIENCE = 180                                  # seconds before giving up on one page


def size(wide: float, tall: float) -> tuple[int, int]:
    """How large to draw a page of this shape, so that the small print can be read."""
    sheets = max(1, min(4, round(wide / tall / SHEET)))
    scale = (SHARP * sheets / (wide * tall)) ** 0.5
    return max(1, round(wide * scale)), max(1, round(tall * scale))


def read(path: str, page: int, shape: tuple[float, float], job: Job | None = None) -> str | None:
    """The words on one page, counting from 1, or None if it could not be read this time.
    Raises Unreadable if there is nothing here to read with."""
    picture = pdf.grey(path, page, *size(*shape), job)
    for program in PROGRAMS if picture else ():
        try:
            code, out, _ = pdf.run([program, "stdin", "stdout", "--tessdata-dir", FOLDER, "-l", "eng"],
                                   job, PATIENCE, picture, gentle=True)
        except pdf.Unreadable:
            continue
        return out.decode("utf-8", "replace") if not code and not (job and job.cancelled) else None
    if picture:
        raise pdf.Unreadable("Tesseract could not be started, so scanned pages can't be searched")
    return None
