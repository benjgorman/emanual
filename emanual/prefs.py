# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""What eManuAL remembers: options, places, bookmarks, covers, and the words of manuals it has already read.

This is the only module allowed to write, and it only writes in eManuAL's own folder. If that
fails, everything still works until eManuAL closes.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import asdict, dataclass

from . import fold

PAPERS = ("original", "warm", "dim")
PACES = ("gentle", "steady", "quick")
ORDERS = ("title", "system", "recent", "newest")
LAYOUTS = ("shelf", "list", "flow")
HOLDS = ("level", "left", "right")            # how the handheld is held while reading, and which way it was turned
REMEMBERED = 400                                # places
LARGEST = 2_000_000                             # letters; far beyond any manual


@dataclass
class Place:
    """Where someone was, kept without being asked. Positions are shares of a page, so they fit any zoom."""
    page: int = 0
    down: float = 0.0
    across: float = 0.0
    zoom: float = 1.0                           # 0 shows whole pages; 1 fits the width
    pages: int = 0
    finished: bool = False

    @property
    def under_way(self) -> bool:
        """Whether there is a place worth going back to, and not only a manual that has been opened."""
        return not self.finished and (self.page > 0 or self.down > 0.6)


class Prefs:
    def __init__(self, folder: str = ""):
        self.folder = folder
        self.path = os.path.join(folder, "settings.json") if folder else ""
        self.calm = False                       # reduced motion
        self.present = True                     # AL is here at all
        self.chatty = True                      # and says things
        self.everything = False                 # list games without a manual too
        self.layout = LAYOUTS[0]                # how the collection is shown
        self.order = ORDERS[0]                  # and arranged
        self.ribbons = True                     # and whether covers show that there is a page to go back to
        self.paper = PAPERS[0]
        self.pace = PACES[1]
        self.hold = HOLDS[0]
        self.places: dict[str, Place] = {}      # every manual that has been opened, the latest first
        self.bookmarks: dict[str, list[int]] = {}       # manual -> pages somebody chose to mark
        self.saved = True
        try:
            with open(self.path, "rb") as handle:
                data = json.load(handle)
            self.calm = data.get("reduced_motion") is True
            self.present = data.get("show_al") is not False
            self.chatty = data.get("comments") is not False
            self.everything = data.get("every_game") is True
            self.layout = data["layout"] if data.get("layout") in LAYOUTS else self.layout
            # Before 1.0.0-rc.7 there were three kinds of mark.
            self.ribbons = data["ribbons"] is True if "ribbons" in data else \
                bool({"place", "bookmark"} & set(data.get("marks", ("place",))))
            self.order = data["arranged"] if data.get("arranged") in ORDERS else self.order
            self.paper = data["paper"] if data.get("paper") in PAPERS else self.paper
            self.pace = data["scrolling"] if data.get("scrolling") in PACES else self.pace
            self.hold = data["held"] if data.get("held") in HOLDS else self.hold
            # Before 1.0.0-rc.5 the places were called bookmarks, and there was no other kind.
            self.places = _places(data.get("places", data.get("bookmarks")))
            self.bookmarks = _pages(data.get("bookmarks"))
        except (OSError, ValueError, AttributeError, TypeError):
            pass                                # missing or damaged: start again

    def mark(self, key: str, place: Place) -> None:
        """Keep a place, and put it at the front of the recent ones."""
        self.places.pop(key, None)
        self.places = {key: place, **dict(list(self.places.items())[:REMEMBERED - 1])}
        self.save()

    def forget(self) -> None:
        """Every place. Bookmarks were put there on purpose, so they stay."""
        self.places = {}
        self.save()

    def say(self, key: str, place: Place | None, before: dict[str, Place]) -> None:
        """Somebody says how far they have got. That is not the same as opening it, so it doesn't become the
        latest one: it goes where it was before, or at the end."""
        places = {**before, **self.places, key: place}
        self.places = {k: p for k, p in places.items() if p and (k == key or k in self.places)}
        self.save()

    def bookmark(self, key: str, page: int) -> bool:
        """Put a ribbon in, or take it out if there is one. Returns whether there is one now."""
        pages = self.bookmarks.pop(key, [])
        there = page not in pages
        pages = sorted([*pages, page]) if there else [other for other in pages if other != page]
        if pages:
            self.bookmarks[key] = pages
        self.save()
        return there

    def ribbon(self, key: str) -> bool:
        """Whether its cover has a ribbon: there is a page to go back to, kept for someone or marked by them."""
        place = self.places.get(key)
        return self.ribbons and (bool(place and place.under_way) or key in self.bookmarks)

    def save(self) -> None:
        data = {"reduced_motion": self.calm, "show_al": self.present, "comments": self.chatty,
                "every_game": self.everything, "layout": self.layout, "arranged": self.order,
                "ribbons": self.ribbons, "paper": self.paper, "scrolling": self.pace, "held": self.hold,
                "places": {key: asdict(place) for key, place in self.places.items()},
                "bookmarks": self.bookmarks}
        self.saved = bool(self.path) and _write(self.path, data)

    # The words of a manual, so that searching it again is instant ------------------------------------

    def _words(self, key: str) -> str:
        return os.path.join(self.folder, "text", hashlib.sha1(key.encode("utf-8", "replace")).hexdigest()[:20] + ".json")

    def recall(self, key: str, stamp: tuple[int, int]) -> dict[int, str] | None:
        """The words of every page read so far, or None if this file has never been looked at."""
        if not self.folder:
            return None
        try:
            with open(self._words(key), "rb") as handle:
                data = json.load(handle)
            if data["manual"] == key and data["stamp"] == list(stamp):
                return {int(page) - 1: str(text) for page, text in data["read"].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        return None

    def remember(self, key: str, stamp: tuple[int, int], pages: dict[int, str]) -> None:
        """Kept for good, because reading a scan takes minutes and its words take no room at all."""
        if self.folder and sum(map(len, pages.values())) <= LARGEST:
            _write(self._words(key), {"manual": key, "stamp": list(stamp),
                                      "read": {str(page + 1): text for page, text in sorted(pages.items())}})

    # The covers, so that the shelf is full the moment it is opened --------------------------------------

    def _cover(self, key: str, stamp: tuple[int, int]) -> str:
        name = hashlib.sha1(f"{key}|{stamp[0]}|{stamp[1]}".encode("utf-8", "replace")).hexdigest()[:20]
        return os.path.join(self.folder, "covers", f"{name}.jpg")

    def cover(self, key: str, stamp: tuple[int, int]) -> bytes | None:
        if not self.folder:
            return None
        try:
            with open(self._cover(key, stamp), "rb") as handle:
                return handle.read()
        except OSError:
            return None

    def cover_shape(self, key: str, stamp: tuple[int, int]) -> float | None:
        """Width divided by height, without reading the whole picture."""
        if not self.folder:
            return None
        try:
            with open(self._cover(key, stamp), "rb") as handle:
                return fold.shape(handle.read(2048))
        except OSError:
            return None

    def has_cover(self, key: str, stamp: tuple[int, int]) -> bool:
        return bool(self.folder) and os.path.exists(self._cover(key, stamp))

    def keep_cover(self, key: str, stamp: tuple[int, int], picture: bytes) -> None:
        if self.folder:
            _store(self._cover(key, stamp), picture)

    def tidy_covers(self, manuals: list[tuple[str, tuple[int, int]]]) -> None:
        """Forget the covers of manuals that have gone or been replaced."""
        wanted = {os.path.basename(self._cover(key, stamp)) for key, stamp in manuals}
        try:
            for entry in os.scandir(os.path.join(self.folder, "covers")) if self.folder else ():
                if entry.name.endswith((".jpg", ".new")) and entry.name not in wanted:
                    os.remove(entry.path)
        except OSError:
            pass


def _write(path: str, data: dict) -> bool:
    return _store(path, json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "replace"))


def _store(path: str, data: bytes) -> bool:
    draft = path + ".new"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(draft, "wb") as handle:
            handle.write(data)
        os.replace(draft, path)                 # never leaves a half-written file behind
        return True
    except OSError:
        return False


def _places(data: object) -> dict[str, Place]:
    places = {}
    for key, value in data.items() if isinstance(data, dict) else ():
        try:
            places[str(key)] = Place(max(0, int(value["page"])), _share(value["down"]), _share(value["across"]),
                                     max(0.0, min(4.0, float(value["zoom"]))), max(0, int(value["pages"])),
                                     value.get("finished") is True)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return places


def _pages(data: object) -> dict[str, list[int]]:
    """The deliberate bookmarks. Anything else there is from an older version, or damage."""
    found = {}
    for key, pages in data.items() if isinstance(data, dict) else ():
        if isinstance(pages, list):
            found[str(key)] = sorted({page for page in pages if type(page) is int and page >= 0})
    return {key: pages for key, pages in found.items() if pages}


def _share(value: object) -> float:
    return max(0.0, min(1.0, float(value)))
