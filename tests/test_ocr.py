# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Reading scanned manuals: once, one page at a time, only when someone searches."""

import hashlib
import json
import os
import shutil
import threading
import time

import makepdf
import pygame
import pytest

from emanual import book, ocr, pad, pdf, reader
from emanual.book import Book
from emanual.library import Game
from emanual.loader import Job
from emanual.prefs import Prefs

PRINT = "This page has quite enough words of its own to be searched without any help from AL"


class Reading:
    """Stands in for Tesseract. Each page waits until it is let through."""

    def __init__(self, monkeypatch, texts: dict[int, str | None]):
        self.texts, self.asked, self.busy, self.gate = texts, [], 0, threading.Semaphore(0)
        monkeypatch.setattr(ocr, "read", self.read)

    def read(self, path: str, page: int, shape: tuple, job: Job) -> str | None:
        self.asked.append(page)
        self.busy += 1
        assert self.busy == 1, "two pages at once"
        while not self.gate.acquire(timeout=0.002):
            if job.cancelled:
                break
        self.busy -= 1
        return None if job.cancelled else self.texts.get(page, "")

    def let(self, pages: int) -> None:
        self.gate.release(pages)


def until(true, limit: float = 10) -> None:
    started = time.monotonic()
    while not true():
        assert time.monotonic() - started < limit
        time.sleep(0.002)


@pytest.fixture
def scan(tmp_path):
    path = makepdf.scanned(tmp_path / "scan.pdf", "Scan", 4, height=200)
    return Game("Scan", "snes", manual=str(path), key="scan", stamp=(1, 1))


@pytest.fixture
def open_book(tmp_path, monkeypatch):
    monkeypatch.setattr(book, "WAIT", 0)        # there are no first pages to give a head start to
    books = []

    def opened(game: Game) -> Book:
        books.append(Book(game, Prefs(str(tmp_path / "home")), lambda *_: None))
        until(lambda: books[-1].words is not None)
        return books[-1]
    yield opened
    for one in books:
        one.close()


def test_a_scan_is_read_page_by_page_and_only_when_asked(scan, open_book, monkeypatch, tmp_path):
    before = hashlib.sha1(open(scan.manual, "rb").read()).digest()
    reading = Reading(monkeypatch, {1: "Welcome", 2: "Throw the gre-\nnade", 4: "The end"})
    book = open_book(scan)
    time.sleep(0.05)
    assert book.words == [""] * 4 and not reading.asked and book.progress is None
    book.study()
    assert book.progress == (1, 4)
    reading.let(2)
    until(lambda: book.progress == (3, 4))
    assert book.words == ["Welcome", "Throw the grenade", "", ""]
    kept, = (tmp_path / "home" / "text").iterdir()
    assert json.loads(kept.read_text())["read"] == {"1": "Welcome", "2": "Throw the grenade"}
    reading.let(2)
    until(lambda: not book.progress)
    assert reading.asked == [1, 2, 3, 4] and book.words[3] == "The end"
    assert hashlib.sha1(open(scan.manual, "rb").read()).digest() == before

    again = open_book(scan)                     # read once, remembered for good
    again.study()
    assert again.words == book.words and not again.progress and len(reading.asked) == 4
    changed = open_book(Game("Scan", "snes", manual=scan.manual, key="scan", stamp=(1, 2)))
    assert changed.unread == [0, 1, 2, 3]


def test_closing_keeps_what_was_read_and_carries_on_later(scan, open_book, monkeypatch):
    reading = Reading(monkeypatch, {page: f"Page {page}" for page in range(1, 5)})
    book = open_book(scan)
    book.study()
    reading.let(1)
    until(lambda: reading.asked == [1, 2] and reading.busy)
    book.close()                                # even in the middle of a page
    until(lambda: not reading.busy)
    reading.let(9)
    book = open_book(scan)
    assert book.words[0] == "Page 1" and book.unread == [1, 2, 3]
    book.study()
    until(lambda: not book.unread)
    assert reading.asked.count(1) == 1 and book.words == [f"Page {page}" for page in range(1, 5)]


def test_only_pages_without_words_of_their_own_are_read(scan, open_book, monkeypatch):
    monkeypatch.setattr(pdf, "words", lambda *_: [PRINT, "Scanned by someone", PRINT, "\ue000" * 90])
    reading = Reading(monkeypatch, {2: "Two", 4: "Four"})
    reading.let(9)
    book = open_book(scan)
    assert book.words == [PRINT, "", PRINT, ""]
    book.study()
    until(lambda: not book.unread)
    assert reading.asked == [2, 4] and book.words == [PRINT, "Two", PRINT, "Four"]


def test_a_page_that_fails_is_tried_again_another_day(scan, open_book, monkeypatch):
    reading = Reading(monkeypatch, {1: "One", 2: None, 3: "Three", 4: "Four"})
    reading.let(99)
    book = open_book(scan)
    book.study()
    until(lambda: not book.unread)
    assert book.words == ["One", "", "Three", "Four"] and open_book(scan).unread == [1]


def test_nothing_to_read_with(scan, open_book, monkeypatch):
    monkeypatch.setattr(ocr, "PROGRAMS", ("no-such-program",))
    book = open_book(scan)
    book.study()
    until(lambda: not book.unread)
    assert book.words == [""] * 4 and not book.progress


def test_pages_are_drawn_large_enough_to_read():
    for wide, tall, sheets in ((396, 612, 1), (340, 340, 1), (792, 612, 2), (612, 396, 2), (2000, 400, 4)):
        across, down = ocr.size(wide, tall)
        assert abs(across * down / (sheets * ocr.SHARP) - 1) < 0.01 and abs(across / down - wide / tall) < 0.01


@pytest.mark.skipif(not shutil.which("tesseract") and os.uname().machine != "aarch64", reason="needs Tesseract")
def test_real_pages_are_really_read(tmp_path):
    path = str(makepdf.scanned(tmp_path / "scan.pdf", "Scan", 3, height=1400))
    text = ocr.read(path, 2, (396, 612)) or ""
    assert "connectors" in text and "cartridge" in text
    assert ocr.read(path, 99, (396, 612)) is None
    job = Job()
    job.cancel()
    assert ocr.read(path, 2, (396, 612), job) is None


# On screen ------------------------------------------------------------------------------------------------------

def typed(pilot, word: str) -> None:
    for letter in word:
        pilot.top.type(letter)
    pilot.app.dirty = True
    pilot.frame()


def arrived(pilot, true) -> None:
    pilot.wait(true)
    pilot.frame()


def test_matches_appear_while_al_is_still_reading(pilot, monkeypatch):
    reading = Reading(monkeypatch, {2: "a grenade", 3: "nothing", 4: "two grenades, one GRENADE", 6: "grenade"})
    pilot.read("Mothlight")
    page = pilot.top
    book, pages = page.book, len(page.book.sizes)
    pilot.press(pad.SEARCH)
    arrived(pilot, lambda: pilot.top.progress())
    typed(pilot, "grenade")
    assert pilot.top.results == (f"reading 1 of {pages}", []) and pilot.top.voice(pilot.app)[0] == "reading"
    pilot.press(pad.START)                      # there is no need to wait here for a first match
    assert isinstance(pilot.top, reader.Mentions) and not pilot.top.rows
    reading.let(2)
    arrived(pilot, lambda: pilot.top.rows)
    assert [row.page for row in pilot.top.rows] == [1]
    reading.let(2)
    arrived(pilot, lambda: len(pilot.top.rows) == 2)
    pilot.press(pad.DOWN)
    reading.let(2)
    arrived(pilot, lambda: len(pilot.top.rows) == 3)
    assert pilot.top.rows[pilot.top.cursor].page == 3       # the cursor stays with its page
    pilot.press(pad.SELECT)
    assert pilot.top is page and page.view.page == 3 and book.progress      # and he carries on meanwhile

    pilot.press(pad.SEARCH)
    assert pilot.top.text == "grenade" and pilot.top.results[0].startswith("on 3 pages, reading 7")
    pilot.press(pad.BACK)
    assert pilot.top is page and book.progress              # the next search will need them too
    pilot.press(pad.SEARCH)
    reading.let(pages)
    arrived(pilot, lambda: not book.unread)
    assert pilot.top.results[0] == "on 3 pages" and pilot.top.voice(pilot.app)[0] == "ask-words"


def test_al_starts_on_a_scan_once_somebody_stays_and_keeps_it_to_himself(pilot, monkeypatch):
    reading = Reading(monkeypatch, {2: "a grenade"})
    page = pilot.read("Mothlight").top
    pilot.run(reader.GLANCE - 200)
    assert not page.book.progress and not reading.asked     # only a glance so far
    quiet = pilot.picture()
    pilot.run(400)
    until(lambda: reading.asked == [1])
    reading.let(3)
    until(lambda: reading.asked == [1, 2, 3, 4])
    pilot.run(2000)
    assert pilot.top is page and not page.showing and not pilot.app.canvas.cast
    assert pygame.image.tobytes(pilot.picture(), "RGB") == pygame.image.tobytes(quiet, "RGB")
    pilot.press(pad.SEARCH)
    typed(pilot, "grenade")
    assert pilot.top.results[0].startswith("on 1 page, reading 4 of")       # what he has read is ready
    pilot.press(pad.BACK, pad.BACK)
    until(lambda: not reading.busy)
    assert pilot.app.stack == [pilot.top]                   # and nothing is read once a manual is closed
    pilot.run(reader.GLANCE * 2)
    assert reading.asked == [1, 2, 3, 4]
    pilot.read("Mothlight").run(reader.GLANCE + 100)
    until(lambda: reading.asked == [1, 2, 3, 4, 4])


def test_al_only_looks_at_the_pictures_in_a_manual_with_words(pilot, monkeypatch):
    reading = Reading(monkeypatch, {})
    reading.let(99)
    page = pilot.read("The Clockwork Orchard").run(reader.GLANCE + 100).top
    until(lambda: page.book.words is not None and not page.book.unread)
    assert reading.asked == [1, 13, 25] and len(page.book.words) == 36


def test_al_mutters_now_and_then_while_reading(pilot, monkeypatch):
    Reading(monkeypatch, {})
    pilot.read("Mothlight").press(pad.SEARCH)
    arrived(pilot, lambda: pilot.top.progress())
    said = set()
    for _ in range(5):
        said.add(pilot.top.remark(pilot.app)[0])
        assert pilot.top.remark(pilot.app)[1] == "sit-study"
        pilot.run(pilot.top.MUTTERS + 100)
    assert len(said) == 5 and not pilot.app.asleep          # nobody dozes off in the middle of a page
    pilot.top.reader.book.close()


def test_a_word_that_is_nowhere_says_so_once_everything_is_read(pilot, monkeypatch):
    reading = Reading(monkeypatch, {2: "a grenade"})
    pilot.read("Mothlight").press(pad.SEARCH)
    arrived(pilot, lambda: pilot.top.progress())
    typed(pilot, "zeppelin")
    pilot.press(pad.START)
    assert pilot.top.voice(pilot.app)[0] == "reading"
    reading.let(99)
    pilot.wait()
    assert pilot.top.voice(pilot.app)[0] == "not-found" and not pilot.top.rows
    pilot.press(pad.SELECT, pad.DOWN, pad.PAGE_DOWN, pad.BACK)
    assert isinstance(pilot.top, reader.Asking)
