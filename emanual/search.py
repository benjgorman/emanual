# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Finding words in a manual, and games by title. Plain, case-insensitive and accent-insensitive."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .library import Game, fold, order

ENOUGH = 40                                     # letters; fewer than this is a stamp, not a page of text


@dataclass(frozen=True)
class Match:
    page: int                                   # counting from 0
    count: int                                  # how often it appears there
    before: str                                 # begins or ends with an ellipsis if there was more
    found: str
    after: str


def flow(text: str) -> str:
    """One page as a single line, with words that were split across lines put back together."""
    return " ".join(re.sub(r"(\w)[-\u00ad]\n\s*(?=[a-z])", r"\1", text).split())


def swept(text: str) -> str:
    """Without the specks and borders that were taken for punctuation when a scan was read."""
    return " ".join(word for word in text.split() if word in "&+-/" or any(c.isalnum() for c in word))


def usable(text: str) -> bool:
    """Whether a page has words of its own, not just a stamp from whoever scanned it, or nonsense."""
    letters = sum(c.isalnum() for c in text)
    return letters >= ENOUGH and letters * 2 > len(text.replace(" ", ""))


def find(pages: list[str], query: str, room: int = 60) -> list[Match]:
    """The pages that mention the query, each with a little of what surrounds the first mention."""
    wanted = fold(" ".join(query.split()))
    if not wanted:
        return []
    matches = []
    for number, text in enumerate(pages):
        folded = fold(text)
        at = folded.find(wanted)
        if at >= 0:
            end = at + len(wanted)
            def near(piece: str) -> bool:
                return len(piece) <= room
            matches.append(Match(number, folded.count(wanted), clip(text[:at][-room * 2:], near, True),
                                 text[at:end], clip(text[end:][:room * 2], near)))
    return matches


def clip(text: str, fits: Callable[[str], bool], front: bool = False) -> str:
    """Drop whole words from one end until what is left fits, and mark where they were."""
    words = text.split(" ")
    while words and not fits(text):
        words = words[1:] if front else words[:-1]
        text = "\u2026" + " ".join(words).lstrip("\u2026") if front else " ".join(words).rstrip("\u2026") + "\u2026"
    return text if words else ""


def titles(games: Iterable[Game], query: str) -> list[Game]:
    """Games whose title has every word, with titles that start with the query first."""
    wanted = fold(query).split()
    if not wanted:
        return []
    start = " ".join(wanted)
    found = [g for g in games if all(word in fold(g.name) for word in wanted)]
    return sorted(found, key=lambda g: (not order(g)[0].startswith(start), order(g)))
