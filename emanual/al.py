# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""AL, who looks after the collection: what he says, and how he looks while saying it.

He is quietly proud of every manual in his care, and delighted when someone takes an interest. He
makes the occasional remark and then steps aside. Nothing repeats until every line for that
situation has been used.
"""

from __future__ import annotations

import json
import os
import random
from collections.abc import Callable
from string import Formatter

CHARACTER = os.path.join(os.path.dirname(__file__), "character")     # his lines and pictures, under their own licence


def _lines() -> dict:
    """Empty in a version that has been shared without him."""
    try:
        with open(os.path.join(CHARACTER, "lines.json"), "rb") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return {}


_known = _lines()
LINES: dict[str, list[str]] = _known.get("lines", {})
STANDING: dict[str, str] = _known.get("standing", {})   # the move that goes with each situation
SITTING: dict[str, str] = _known.get("sitting", {})


class Script:
    """Hands out lines without repeating itself."""

    def __init__(self, seed: int | None = None):
        self._random = random.Random(seed)
        self._left: dict[str, list[str]] = {}

    def line(self, situation: str, fits: Callable[[str], bool] = bool, **facts: str) -> str:
        """The next line for a situation, skipping any that lack a fact or come out too long."""
        known = {name for name, value in facts.items() if value}
        for _ in range(2):
            pool = self._left.setdefault(situation, [])
            for index, text in enumerate(pool):
                if needs(text) <= known and fits(text.format(**facts)):
                    return pool.pop(index).format(**facts)
            fresh = list(LINES.get(situation, ()))
            self._random.shuffle(fresh)
            self._left[situation] = fresh
        return ""


def needs(text: str) -> set[str]:
    return {name for _, name, _, _ in Formatter().parse(text) if name}
