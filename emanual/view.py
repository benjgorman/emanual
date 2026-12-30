# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Where the reader is looking. The pages form one long strip, and the screen is a window onto it.

Nothing here draws or loads anything. Movement always aims at a target and eases towards it, so
scrolling, turning pages and stopping all feel the same.
"""

from __future__ import annotations

import math
from bisect import bisect_right

GAP = 6                                         # between pages
LADDER = (0.0, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0)     # 0 shows a whole page, 1 fits the width
PAGE, WIDTH, CLOSE = 0.0, 1.0, 2.0
EASE = 70                                       # milliseconds to cover about two thirds of the way


class View:
    def __init__(self, sizes: list[tuple[float, float]], zoom: float = WIDTH, wide: int = 640, tall: int = 480):
        self.sizes, self.wide, self.tall = sizes, wide, tall
        self.x = self.y = self.to_x = self.to_y = 0.0
        self.zoom = zoom
        self._spot = (0, 0.0, 0.5)              # where the reader was before looking at the whole page
        self._lay_out()
        self.place(0, 0.0, 0.5)

    def _lay_out(self) -> None:
        self.boxes, self.tops, y = [], [], 0
        for wide, tall in self.sizes:
            scale = self.wide * self.zoom / wide if self.zoom else min(self.wide / wide, self.tall / tall)
            self.boxes.append((max(1, round(wide * scale)), max(1, round(tall * scale))))
            self.tops.append(y)
            y += self.boxes[-1][1] + GAP
        self.span = max(wide for wide, _ in self.boxes)
        # A page shorter than the screen can sit in the middle of it, even the first and the last.
        self.first = min(0, (self.boxes[0][1] - self.tall) / 2)
        self.last = max(self.first, y - GAP - self.tall, self.tops[-1] + (self.boxes[-1][1] - self.tall) / 2)

    # Where are we? ----------------------------------------------------------------------------------

    def _page_at(self, y: float) -> int:
        return max(0, bisect_right(self.tops, y + self.tall / 2) - 1)

    @property
    def page(self) -> int:
        """The page in the middle of the screen, counting from 0."""
        return self._page_at(self.y)

    @property
    def bound_for(self) -> int:
        """The page that will be in the middle once everything has stopped moving."""
        return self._page_at(self.to_y)

    @property
    def roam(self) -> float:
        """How far there is to move sideways."""
        return max(0, self.span - self.wide)

    @property
    def at_end(self) -> bool:
        return self.y >= self.last - 2

    @property
    def moving(self) -> bool:
        return (self.x, self.y) != (self.to_x, self.to_y)

    def bookmark(self) -> tuple[int, float, float]:
        """The page, and how far down and across it the middle of the screen is."""
        page = self.bound_for
        down = (self.to_y + self.tall / 2 - self.tops[page]) / self.boxes[page][1]
        across = (self.to_x + self.wide / 2) / self.span if self.roam else 0.5
        return page, max(0.0, min(1.0, down)), max(0.0, min(1.0, across))

    def visible(self) -> list[tuple[int, int, int, int, int]]:
        """(page, left, top, width, height) for every page that is on screen, in whole pixels."""
        x, y, found = round(self.x), round(self.y), []
        page = max(0, bisect_right(self.tops, y) - 1)
        while page < len(self.boxes) and self.tops[page] < y + self.tall:
            wide, tall = self.boxes[page]
            if self.tops[page] + tall > y:
                left = (max(self.span, self.wide) - wide) // 2 - x
                found.append((page, left, self.tops[page] - y, wide, tall))
            page += 1
        return found

    # Moving -----------------------------------------------------------------------------------------

    def _aim(self, x: float, y: float) -> None:
        self.to_x = max(0.0, min(self.roam, x))
        self.to_y = max(self.first, min(self.last, y))

    def arrive(self) -> None:
        self.x, self.y = self.to_x, self.to_y

    def place(self, page: int, down: float, across: float) -> None:
        """Put this spot in the middle of the screen, or as near to it as the edges allow."""
        page = max(0, min(len(self.boxes) - 1, page))
        self._aim(across * self.span - self.wide / 2, self.tops[page] + down * self.boxes[page][1] - self.tall / 2)
        self.arrive()

    def set_zoom(self, zoom: float) -> None:
        """Change size around whatever is in the middle of the screen. Looking at the whole page and
        then closer again comes back to the same words."""
        spot = self.bookmark()
        if self.zoom == PAGE and self._spot[0] == spot[0]:
            spot = self._spot
        self._spot, self.zoom = spot, zoom
        self._settle_at(spot)

    def resize(self, wide: int, tall: int) -> None:
        """The window is another shape now. Stay at the same words."""
        spot, self.wide, self.tall = self.bookmark(), wide, tall
        self._settle_at(spot)

    def _settle_at(self, spot: tuple[int, float, float]) -> None:
        self._lay_out()
        self.place(*spot)
        if self.zoom == PAGE:
            self.go(spot[0])
            self.arrive()

    def step_zoom(self, step: int) -> bool:
        rung = min(range(len(LADDER)), key=lambda i: abs(LADDER[i] - self.zoom))
        zoom = LADDER[max(0, min(len(LADDER) - 1, rung + step))]
        if zoom == self.zoom:
            return False
        self.set_zoom(zoom)
        return True

    def nudge(self, right: float, down: float) -> None:
        self._aim(self.to_x + right, self.to_y + down)

    def go(self, page: int) -> None:
        """Glide to the top of a page. From far away, start close by instead of racing past everything."""
        page = max(0, min(len(self.boxes) - 1, page))
        self._aim(self.to_x, self.tops[page] + min(0, (self.boxes[page][1] - self.tall) / 2))
        away = self.to_y - self.y
        if abs(away) > self.tall * 1.5:
            self.y = self.to_y - math.copysign(self.tall * 0.5, away)

    def turn(self, step: int) -> None:
        page = self.bound_for + step
        if page >= len(self.boxes):
            self._aim(self.to_x, self.last)     # there is no next page, but there may be more of this one
        else:
            self.go(page)

    def settle(self, milliseconds: float, still: bool = False) -> bool:
        """Move towards the target. Returns whether anything moved. still: reduced motion."""
        if not self.moving:
            return False
        share = 1.0 if still else 1 - math.exp(-milliseconds / EASE)
        self.x += (self.to_x - self.x) * share
        self.y += (self.to_y - self.y) * share
        if abs(self.to_x - self.x) < 0.5 and abs(self.to_y - self.y) < 0.5:
            self.arrive()
        return True
