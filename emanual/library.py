# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Finds the manuals on the card and the games they belong to. This module never writes.

A game's manual is, in this order:
  1. the <manual> in the frontend's gamelist.xml, including anything it scraped since then
  2. a PDF named after the game in a manuals folder, which is where the frontend itself looks
Any PDF left over in those folders is still listed, under its own file name.
"""

from __future__ import annotations

import os
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass, field

from .platforms import Platform
from .systems import System

MANUALS = ("manuals", "media/manuals")          # KNULLI's own scraper, and Skraper's
NOT_GAMES = {"tools", "imageviewer", "mplayer", "screenshots", "recordings", "music"}
TAGS = re.compile(r"\s*[(\[][^)\]]*[)\]]")      # (Europe), [b1] and so on


class Cancelled(Exception):
    pass


class Progress:
    """Written by the worker thread and read by the interface."""
    def __init__(self) -> None:
        self.label = ""
        self.done = 0
        self.total = 0
        self.found = 0
        self.cancelled = False

    def check(self) -> None:
        if self.cancelled:
            raise Cancelled


@dataclass(eq=False)
class Game:
    name: str
    system: str                                 # its folder inside roms
    file: str = ""                              # the game itself, without its folder or type
    manual: str = ""                            # full path; empty: there isn't one
    key: str = ""                               # what bookmarks are kept under
    stamp: tuple[int, int] = (0, 0)             # size and time of the manual, to notice a new one


@dataclass
class Shelf:
    """One system's manuals."""
    folder: str
    name: str
    games: list[Game] = field(default_factory=list)
    missing: list[Game] = field(default_factory=list)


@dataclass
class Library:
    root: str
    shelves: list[Shelf] = field(default_factory=list)

    def games(self, everything: bool = False) -> list[Game]:
        return sorted((g for s in self.shelves for g in s.games + (s.missing if everything else [])), key=order)

    def by_key(self) -> dict[str, Game]:
        return {g.key: g for s in self.shelves for g in s.games}


def fold(text: str) -> str:
    """Lower case without accents, and never a different length, so positions still match."""
    return "".join((unicodedata.normalize("NFD", c)[:1] or c).lower()[:1] or c for c in text)


def order(game: Game) -> tuple[str, str, str]:
    name = fold(game.name).strip()
    for article in ("the ", "a "):
        name = name.removeprefix(article)
    return name, game.system, game.file


def initial(game: Game) -> str:
    letter = order(game)[0][:1]
    return letter if letter.isalpha() else "#"


class Card:
    """Looks things up by listing each folder once, because asking about files one by one is slow."""

    def __init__(self, platform: Platform, root: str):
        self.platform = platform
        self.root = root
        self._folders: dict[str, dict[str, os.DirEntry]] = {}

    def folder(self, path: str) -> dict[str, os.DirEntry]:
        """Lower-case name -> entry. Links are left out, and so is anything hidden."""
        path = os.path.normpath(path)
        if path not in self._folders:
            try:
                with os.scandir(path) as entries:
                    self._folders[path] = {e.name.lower(): e for e in entries
                                           if not e.name.startswith(".") and not e.is_symlink()}
            except OSError:
                self._folders[path] = {}
        return self._folders[path]

    def find(self, path: str) -> os.DirEntry | None:
        folder, name = os.path.split(os.path.normpath(path))
        return self.folder(folder).get(name.lower())

    def resolve(self, text: str | None, system: str) -> str:
        """A path from a game list. It may be relative, or name where the card is usually mounted."""
        path = (text or "").strip()
        usual = self.platform.root + "/"
        if path.startswith(usual) and not path.startswith(self.root + "/"):
            path = os.path.join(self.root, path[len(usual):])
        return os.path.normpath(os.path.join(system, path)) if path else ""

    def walk(self, path: str, depth: int = 3) -> Iterator[os.DirEntry]:
        """Every file below a folder."""
        for entry in self.folder(path).values():
            if entry.is_file(follow_symlinks=False):
                yield entry
            elif depth and entry.is_dir(follow_symlinks=False):
                yield from self.walk(entry.path, depth - 1)


def scan(platform: Platform, systems: dict[str, System], root: str, progress: Progress) -> Library:
    card, library = Card(platform, root), Library(root)
    roms = os.path.join(root, platform.roms)
    os.listdir(roms)                            # raises if the card is not there
    folders = sorted(e.name for e in card.folder(roms).values() if e.is_dir(follow_symlinks=False))
    progress.total = len(folders)
    for number, name in enumerate(folders):
        progress.check()
        progress.done, progress.label = number, systems[name].name if name in systems else name
        shelf = _shelf(card, name, systems.get(name))
        if shelf.games or shelf.missing:
            progress.found += len(shelf.games)
            library.shelves.append(shelf)
    progress.done = progress.total
    library.shelves.sort(key=lambda s: fold(s.name))
    return library


def _shelf(card: Card, folder: str, system: System | None) -> Shelf:
    home = os.path.join(card.root, card.platform.roms, folder)
    shelf = Shelf(folder, system.name if system else folder)
    books = {}                                  # name without type -> entry, for every PDF
    for place in MANUALS:
        for entry in card.walk(os.path.join(home, place)):
            if entry.name.lower().endswith(".pdf"):
                books.setdefault(entry.name[:-4].lower(), entry)

    listed: dict[str, dict[str, str]] = {}      # path of the game -> what the lists say about it
    for node in _lists(card, folder, home):
        path = card.resolve(node.findtext("path"), home)
        if path:
            tags = {tag: node.findtext(tag) or "" for tag in ("name", "manual", "hidden")}
            listed.setdefault(path, {}).update({tag: text for tag, text in tags.items() if text})
    if system and folder not in NOT_GAMES:
        for entry in card.folder(home).values():
            if os.path.splitext(entry.name)[1][1:].lower() in system.types:
                listed.setdefault(entry.path, {})

    used = set()
    for path, tags in listed.items():
        entry = card.find(path)
        if not entry:
            continue                            # the game was deleted; its list has not caught up
        file = os.path.splitext(entry.name)[0]
        book = None
        if tags.get("manual", "").lower().endswith(".pdf"):
            book = card.find(card.resolve(tags["manual"], home))
        book = book or books.get(f"{file}-manual".lower()) or books.get(file.lower())
        if book:
            used.add(os.path.normpath(book.path).lower())
        elif tags.get("hidden") == "true" or folder in NOT_GAMES:
            continue
        game = Game(tags.get("name", "").strip() or tidy(file), folder, file)
        (shelf.games if _open(game, book, card) else shelf.missing).append(game)

    for entry in books.values():                # manuals without a game
        if os.path.normpath(entry.path).lower() not in used:
            file = re.sub(r"-manual$", "", entry.name[:-4], flags=re.I)
            game = Game(tidy(file), folder, file)
            if _open(game, entry, card):
                shelf.games.append(game)
    once = {(g.manual, g.name.lower()): g for g in reversed(shelf.games)}      # discs that share one
    shelf.games = list(once.values())
    for games in (shelf.games, shelf.missing):
        _tell_apart(games)
        games.sort(key=order)
    return shelf


def _open(game: Game, book: os.DirEntry | None, card: Card) -> bool:
    """Attach a manual to a game, if there is something in it."""
    try:
        info = book.stat(follow_symlinks=False) if book else None
    except OSError:
        info = None
    if not info or not info.st_size:
        return False
    game.manual = book.path
    game.key = os.path.relpath(book.path, card.root).replace(os.sep, "/")
    game.stamp = info.st_size, int(info.st_mtime)
    return True


def _lists(card: Card, folder: str, home: str) -> Iterator[ET.Element]:
    """Every game in the frontend's list, then whatever it has not merged into that list yet."""
    main = card.find(os.path.join(home, "gamelist.xml"))
    size = 0
    if main:
        try:
            size = main.stat().st_size
        except OSError:
            pass
        yield from _nodes(main.path)
    if card.platform.recovery:
        # Each of these names the size of the list it belongs to. EmulationStation ignores it
        # if that no longer matches, and so do we.
        for entry in card.walk(os.path.join(card.root, card.platform.recovery, folder)):
            if entry.name.lower().endswith(".xml"):
                yield from _nodes(entry.path, str(size))


def _nodes(path: str, version: str = "") -> Iterator[ET.Element]:
    try:
        with open(path, "rb") as handle:
            for event, node in ET.iterparse(handle, ("start", "end")):
                if event == "start":
                    if node.tag == "gameList" and version and node.get("parentHash") != version:
                        return
                elif node.tag == "game":
                    yield node
                    node.clear()                # a big list would otherwise fill memory
    except (OSError, ET.ParseError, ValueError):
        pass                                    # damaged from here on: keep what was read


def tidy(file: str) -> str:
    """A title from a file name: no region or dump details."""
    name = TAGS.sub("", file).replace("_", " ").strip()
    if name.lower().endswith(", the"):
        name = "The " + name[:-5]
    return name or file


def _tell_apart(games: list[Game]) -> None:
    """Two versions of one game get their region back."""
    names: dict[str, list[Game]] = {}
    for game in games:
        names.setdefault(game.name.lower(), []).append(game)
    for same in names.values():
        if len(same) > 1:
            for game in same:
                details = " ".join(t.strip() for t in TAGS.findall(game.file))
                if details and details.lower() not in game.name.lower():
                    game.name += f" {details}"
