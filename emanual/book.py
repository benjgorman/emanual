# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""One open manual: its page shapes, its pictures and its words, all prepared in the background."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from . import ocr, pdf, search
from .library import Game
from .loader import Job, Loader
from .prefs import Prefs

BUDGET = 72_000_000                             # bytes of page pictures to keep
SHARPEST = 5_500_000                            # pixels in one picture; past this, enlarge it instead
AHEAD, BEHIND = 3, 1                            # pages to have ready before they are needed
WAIT = 1.5                                      # seconds the first pages get to themselves


class Book:
    def __init__(self, game: Game, prefs: Prefs, finish: Callable[[int, int, Any], Any]):
        """finish turns (width, height, RGB bytes) into whatever the interface draws with."""
        self.game = game
        self.prefs = prefs
        self.finish = finish
        self.sizes: list[tuple[float, float]] | None = None
        self.error = ""
        self.words: list[str] | None = None     # by page. None until the manual has been looked at
        self.unread: list[int] = []             # pages that are only pictures, until AL gets to them
        self.heard = 0                          # goes up with every page that has been read
        self._studying = threading.Event()
        self._closed = False
        self._opening = self._job = Job()
        self._pages = Loader(self._draw, BUDGET, threads=2)
        threading.Thread(target=self._open, daemon=True).start()

    # For the interface ------------------------------------------------------------------------------

    @property
    def changes(self) -> int:
        return self._pages.changes

    @staticmethod
    def sharp(wide: int, tall: int) -> tuple[int, int]:
        """The size to draw a page at. Beyond a point, more pixels only cost memory."""
        share = min(1.0, (SHARPEST / (wide * tall)) ** 0.5)
        return max(1, round(wide * share)), max(1, round(tall * share))

    def want(self, visible: list[tuple[int, int, int]], boxes: list[tuple[int, int]] | None = None,
             forward: bool = True) -> None:
        """visible holds (page, width, height), most important first. boxes also fetches neighbours."""
        keys = [(page, *self.sharp(wide, tall)) for page, wide, tall in visible]
        if boxes and keys:
            pages = [page for page, _, _ in keys]
            on, back = range(max(pages) + 1, max(pages) + 1 + AHEAD), range(min(pages) - 1, min(pages) - 1 - BEHIND, -1)
            near = [*on[:1], *back, *on[1:]] if forward else [*back, min(pages) - 2, *on[:1]]
            spent = sum(4 * wide * tall for _, wide, tall in keys)
            for page in near:
                if 0 <= page < len(boxes):
                    wide, tall = self.sharp(*boxes[page])
                    spent += 4 * wide * tall
                    if spent > BUDGET * 0.8:
                        break
                    keys.append((page, wide, tall))
        self._pages.want(keys)

    def picture(self, page: int, wide: int, tall: int) -> Any:
        return self._pages.get((page, *self.sharp(wide, tall)))

    def failed(self, page: int, wide: int, tall: int) -> bool:
        key = (page, *self.sharp(wide, tall))
        return self._pages.ready(key) and self._pages.get(key) is None

    def stand_in(self, page: int, wide: int) -> Any:
        """Any picture of this page, preferably one that only has to shrink."""
        sizes = [key for key in self._pages.keys() if key[0] == page]
        if not sizes:
            return None
        return self._pages.get(min(sizes, key=lambda key: (key[1] < wide, abs(key[1] - wide))))

    @property
    def progress(self) -> tuple[int, int] | None:
        """(the page being read, pages) while there is something left to read."""
        left = self.unread
        return (left[0] + 1, len(self.sizes)) if left and self._studying.is_set() else None

    def study(self) -> None:
        """Read every page that is still only a picture, for as long as the manual is open. It takes a while, and
        whatever has been read is kept, so another time carries on from there."""
        self._studying.set()

    def close(self) -> None:
        self._closed = True
        self._opening.cancel()
        self._job.cancel()
        self._studying.set()
        self._pages.close()

    # In the background ------------------------------------------------------------------------------

    def _draw(self, key: tuple[int, int, int], job: Job) -> tuple[Any, int]:
        page, wide, tall = key
        found = pdf.picture(self.game.manual, page + 1, wide, tall, job)
        return (self.finish(*found), 4 * found[0] * found[1]) if found else (None, 0)

    def _open(self) -> None:
        try:
            self.sizes = pdf.sizes(self.game.manual)
        except pdf.Unreadable as error:
            self.error = str(error)
            self.words = []
            return
        self._studying.wait(WAIT)
        read = self.prefs.recall(self.game.key, self.game.stamp)
        if read is None and not self._closed:
            read = self._text()
        if self._closed:
            return
        count = range(len(self.sizes))
        self.words = [read.get(page, "") for page in count]
        self.unread = [page for page in count if page not in read]
        self.heard += 1
        self._study(read)

    def _text(self) -> dict[int, str]:
        """The words that come with the manual, which are better than any that have to be recognised."""
        try:
            pages = [search.flow(page) for page in pdf.words(self.game.manual, self._opening)]
        except pdf.Unreadable:
            return {}
        if self._closed:
            return {}
        read = {page: text for page, text in enumerate(pages[:len(self.sizes)]) if search.usable(text)}
        self.prefs.remember(self.game.key, self.game.stamp, read)
        return read

    def _study(self, read: dict[int, str]) -> None:
        """Read the pictures, one page at a time."""
        self._studying.wait()
        while self.unread:
            self._job = job = Job()
            if self._closed:
                return
            page = self.unread[0]
            try:
                text = ocr.read(self.game.manual, page + 1, self.sizes[page], job)
            except pdf.Unreadable as error:
                print(error)
                self.unread = []
                return
            if job.cancelled:
                continue
            if text is not None:                # otherwise it gets another chance next time
                self.words[page] = read[page] = search.swept(search.flow(text))
                self.prefs.remember(self.game.key, self.game.stamp, read)
            self.unread = self.unread[1:]
            self.heard += 1
