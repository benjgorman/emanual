# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Reads PDFs with Poppler's own tools, which the firmware already has for its menu.

This is the only module that starts another program. Besides Tesseract, on behalf of ocr.py, it only
ever starts these three:

    pdfinfo    how many pages there are, and what shape
    pdftoppm   one page as a picture, at exactly the size it will be shown, or the cover
    pdftotext  the words, if the manual has any

All of them read the manual and write to a pipe, so nothing is unpacked onto the card.
"""

from __future__ import annotations

import os
import re
import subprocess
import time

from .loader import Job

PATIENCE = 40                                   # seconds before giving up on one page
GENTLY = 15                                     # out of 19: how readily to give way to everything else
LONGEST = 5000                                  # pages; far beyond any manual
TYPICAL = (420.0, 595.0)                        # the shape to assume for a page that won't say
QUIET = {**os.environ, "LC_ALL": "C"}           # numbers with a point, whatever the language


class Unreadable(Exception):
    """The message is for the person holding the handheld."""


def run(command: list[str], job: Job | None = None, patience: int = PATIENCE,
        feed: bytes | None = None, gentle: bool = False) -> tuple[int, bytes, bytes]:
    """Returns the exit code, the output and any complaints. feed is what the program is given to read,
    and gentle lets everything else on the handheld go first."""
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL if feed is None else subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=QUIET)
    except OSError as error:
        raise Unreadable(f"{command[0]} could not be started, so manuals can't be opened") from error
    if gentle:
        try:
            os.setpriority(os.PRIO_PROCESS, process.pid, GENTLY)
        except OSError:
            pass
    if job:
        job.on_cancel(process.kill)
    try:
        out, err = process.communicate(feed, timeout=patience)
    except subprocess.TimeoutExpired:
        process.kill()
        out, err = process.communicate()
    return process.returncode, out, err


def sizes(path: str, limit: int = LONGEST) -> list[tuple[float, float]]:
    """The width and height of each page, the way up it is meant to be read."""
    _, out, err = run(["pdfinfo", "-f", "1", "-l", str(limit), path])
    text = out.decode("utf-8", "replace")
    count = re.search(r"^Pages:\s+(\d+)", text, re.M)
    if not count or not int(count[1]):
        if b"password" in err.lower():
            raise Unreadable("This manual is locked with a password")
        raise Unreadable("This manual is damaged, or isn't really a PDF")
    found = {int(n): (float(w), float(h)) for n, w, h in
             re.findall(r"^Page\s+(\d+) size:\s+(\S+) x (\S+) pts", text, re.M)}
    turned = {int(n) for n, angle in re.findall(r"^Page\s+(\d+) rot:\s+(-?\d+)", text, re.M)
              if int(angle) % 180}
    pages, last = [], TYPICAL
    for number in range(1, min(int(count[1]), limit) + 1):
        wide, tall = found.get(number, last)
        if not (wide > 1 and tall > 1 and 0.05 < wide / tall < 20):
            wide, tall = last
        elif number in turned:
            wide, tall = tall, wide
        last = wide, tall
        pages.append(last)
    return pages


def picture(path: str, page: int, wide: int, tall: int, job: Job | None = None) -> tuple[int, int, bytes] | None:
    """One page (counting from 1) as (width, height, RGB bytes), or None if it can't be drawn."""
    started = time.monotonic()
    number = str(page)
    code, out, _ = run(["pdftoppm", "-q", "-cropbox", "-scale-dimension-before-rotation",
                         "-f", number, "-l", number, "-scale-to-x", str(wide), "-scale-to-y", str(tall), path], job)
    if job and job.cancelled:
        return None
    header = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", out[:64])
    if not header:
        print(f"page {page} could not be drawn ({code})")
        return None
    wide, tall = int(header[1]), int(header[2])
    pixels = memoryview(out)[header.end():]
    if len(pixels) < wide * tall * 3:
        return None
    print(f"page {page} at {wide} x {tall}: {(time.monotonic() - started) * 1000:.0f} ms")
    return wide, tall, pixels[:wide * tall * 3]


def grey(path: str, page: int, wide: int, tall: int, job: Job | None = None) -> bytes | None:
    """One page as a grey PGM picture, for reading rather than looking at."""
    number = str(page)
    _, out, _ = run(["pdftoppm", "-q", "-gray", "-cropbox", "-scale-dimension-before-rotation", "-f", number,
                     "-l", number, "-scale-to-x", str(wide), "-scale-to-y", str(tall), path], job, gentle=True)
    return out if out.startswith(b"P5") and not (job and job.cancelled) else None


def cover(path: str, longest: int, job: Job | None = None) -> bytes | None:
    """The first page as a small JPEG, or None if it can't be drawn."""
    _, out, _ = run(["pdftoppm", "-q", "-cropbox", "-jpeg", "-jpegopt", "quality=88", "-f", "1", "-l", "1",
                      "-scale-to", str(longest), path], job)
    return out if out.startswith(b"\xff\xd8") and not (job and job.cancelled) else None


def words(path: str, job: Job | None = None) -> list[str]:
    """The text of each page. Scanned manuals usually give nothing, which is not a fault."""
    _, out, _ = run(["pdftotext", "-q", "-enc", "UTF-8", path, "-"], job, 120)
    pages = out.decode("utf-8", "replace").split("\f")
    return pages[:-1] if len(pages) > 1 and not pages[-1].strip() else pages
