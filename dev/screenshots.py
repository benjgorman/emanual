# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Draw every screen without a window and save it as a PNG.

    python dev/screenshots.py [folder] [size]  default: docs/screenshots 640x480
"""

import random
import sys
import threading
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo
import makepdf
import pygame
from pilot import MARK, Pilot

from emanual import ocr, pad
from emanual.book import Book
from emanual.platforms import KNULLI
from emanual.prefs import Place

MOVES = ("idle", "search", "found", "over", "read", "study", "offended", "asleep")


class Reading:
    """Stands in for Tesseract and stops at chosen pages, so that the pictures always come out the same."""

    def __init__(self, pages: tuple[str, ...]):
        self.pages, self.gate = pages, threading.Semaphore(0)

    def read(self, path: str, page: int, shape: tuple, job) -> str | None:
        while not self.gate.acquire(timeout=0.005):
            if job.cancelled:
                return None
        return self.pages[(page - 1) % len(self.pages)]


# What the scan says, a line for each page, and a word that is in the other one.
WORDS = demo.RESERVED / f"{demo.SCAN}.txt"
PAGES = tuple(WORDS.read_text().splitlines()) if WORDS.exists() else ("Something is behind the door.",) * 8
WORD = "pearl" if WORDS.exists() else "secret"


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/screenshots")
    target.mkdir(parents=True, exist_ok=True)
    size = sys.argv[2] if len(sys.argv) > 2 else "640x480"
    pygame.display.init()
    pygame.display.set_mode(demo.screen(size))
    pilot = Pilot(demo.build("three"))
    pilot.run(400)
    pygame.image.save(pilot.picture(), target / "starting.png")
    app, shelf = pilot.app, pilot.app.stack[0]
    random.seed(4)

    def shot(name: str) -> None:
        pygame.image.save(pilot.picture(), target / f"{name}.png")

    def upright(name: str) -> None:
        """As someone holding it that way sees it."""
        pilot.picture()
        pygame.image.save(app.canvas.surface, target / f"{name}.png")

    def al_alone() -> None:
        """AL on his own, for the documentation."""
        canvas = app.canvas
        canvas.backdrop()
        for place, move in enumerate(MOVES):
            picture = canvas.art.picture("al", canvas.art.moves[move][0][0], 3)
            canvas.surface.blit(picture, (14 + place % 4 * 160, 16 + place // 4 * 130))
        pygame.image.save(canvas.surface.subsurface((0, 0, 640, 280)), target / "al.png")

    def look_at(name: str) -> Pilot:
        pilot.home()
        shelf.found, shelf.place = None, 0
        shelf.stand_at(pilot.game(name))
        return pilot.run(300).wait()

    def write(text: str, wait: bool = True) -> None:
        for letter in text:
            pilot.top.type(letter)
        wait and pilot.wait()

    if app.canvas.present and size == "640x480":
        al_alone()
    pilot.wait()

    # Some history, so that the collection looks loved.
    for name, place in ((demo.SCAN, Place(7, 0.5, 0.5, 1.0, 8, True)), (demo.WORDY, Place(4, 0.32, 0.5, 1.0, 8)),
                        (demo.RACER, Place(4, 0.32, 0.5, 1.0, 8))):
        app.prefs.mark(pilot.game(name).key, place)
    for name, page in ((demo.WORDY, 6), (demo.WORDY, 2), (demo.RACER, 5)):
        app.prefs.bookmark(pilot.game(name).key, page)

    # The shelf
    shelf.welcome(app)
    pilot.run(300).wait()
    shot("shelf-welcome-back")
    pilot.run(9000)
    shot("shelf")
    pilot.press(pad.PAGE_DOWN).run(300).wait()
    shot("shelf-recent")
    pilot.run(16_000).press(pad.PAGE_DOWN).run(300).wait()
    shot("shelf-system")
    pilot.press(pad.BACK, pad.ARRANGE, pad.UP, pad.SELECT).run(900).wait()
    shot("shelf-suggestion")
    pilot.press(pad.OVERVIEW).run(300)
    shot("cupboard")
    card, app.platform = app.platform, replace(app.platform, home=KNULLI.home)      # the folder a handheld would show
    pilot.press(pad.UP, pad.SELECT)
    shot("about")
    app.platform = card
    pilot.press(pad.BACK, pad.BACK, pad.ARRANGE, pad.DOWN, pad.RIGHT).run(300).wait()
    shot("arrange")
    pilot.press(pad.BACK).run(9000).wait()
    shot("shelf-by-system")
    pilot.press(pad.ARRANGE, pad.DOWN, pad.LEFT, pad.BACK)

    # The other two layouts
    look_at(demo.RACER).press(pad.ARRANGE, pad.RIGHT, pad.BACK).run(9000).wait()
    shot("list")
    pilot.press(pad.ARRANGE, pad.RIGHT, pad.BACK).run(300).wait()
    shot("flow")
    pilot.press(pad.RIGHT).run(64)
    shot("flow-moving")
    pilot.press(pad.OVERVIEW, pad.DOWN, pad.DOWN, pad.SELECT, pad.BACK).run(300).wait()
    shot("flow-without-al")
    pilot.press(pad.OVERVIEW, pad.DOWN, pad.DOWN, pad.SELECT, pad.BACK, pad.ARRANGE, pad.RIGHT, pad.BACK, pad.SEARCH)
    write(demo.WORDY.split()[-1].lower())
    shot("search-titles")
    pilot.press(pad.START).run(300).wait()
    shot("search-found")

    # A manual
    drawn, Book.picture = Book.picture, lambda *_: None     # it is far quicker here than on a handheld
    look_at(demo.WORDY).press(pad.SELECT).run(200)
    shot("opening")
    Book.picture = drawn
    pilot.wait().run(300).wait()
    shot("reader")
    pilot.press(pad.PAGE_DOWN).run(300).wait()
    shot("reader-page-turn")
    pilot.press(*MARK).run(200)
    shot("reader-bookmark")
    pilot.press(*MARK, pad.PAGE_UP).run(700)
    pilot.hold(pad.DOWN, 1200).run(1500).wait()
    shot("reader-between-pages")
    pilot.press(pad.PAGE_DOWN).run(700).press(pad.ZOOM_IN, pad.ZOOM_IN).run(300).wait()
    shot("reader-zoomed")
    pilot.press(pad.SELECT, pad.SELECT).run(300).wait()
    shot("reader-whole-page")
    pilot.press(pad.SELECT, pad.SELECT).run(800).press(pad.START).run(300).wait()
    shot("reader-buttons")
    pilot.press(pad.ARRANGE, pad.DOWN).run(300).wait()
    shot("options")
    pilot.press(pad.BACK, pad.OVERVIEW).wait()
    shot("pages")
    look_at(demo.RACER).press(pad.SELECT).wait().press(pad.ARRANGE, pad.DOWN, pad.RIGHT).run(300).wait()
    upright("upright-options")
    pilot.press(pad.START).run(300)
    upright("upright-buttons")
    pilot.press(pad.START).run(5000).wait()
    upright("upright")
    pilot.press(pad.OVERVIEW).wait()
    upright("upright-pages")
    pilot.press(pad.BACK, pad.ARRANGE, pad.DOWN, pad.LEFT)

    # Searching one that has its words in the file
    app.prefs.mark(pilot.game(demo.WORDY).key, Place(0, 0, 0.5, 1.0, 8))
    look_at(demo.WORDY).press(pad.SELECT).wait().run(300).wait()
    shot("reader-cover")
    pilot.press(pad.SEARCH).wait()
    write(WORD)
    shot("search-manual")
    pilot.press(pad.START)
    shot("search-results")
    pilot.press(pad.SELECT).run(600).press(*[pad.PAGE_DOWN] * 8).run(1500).wait()
    shot("reader-finished")
    pilot.press(pad.BACK).run(400).wait()
    shot("shelf-finished")

    # And one that is only pictures
    reading = Reading(PAGES)
    ocr.read = reading.read
    look_at(demo.SCAN).press(pad.SELECT).wait()
    book = pilot.top.book
    pilot.press(pad.SEARCH).wait(lambda: book.progress)
    write("door", False)
    pilot.press(pad.START).run(300)
    shot("scan-waiting")
    pilot.press(pad.BACK, pad.START)
    reading.gate.release(4)
    pilot.wait(lambda: book.progress == (5, 8) and pilot.top.rows)
    shot("scan-results")
    pilot.press(pad.BACK)
    shot("scan-search")
    reading.gate.release(999)
    look_at(demo.SCAN).run(70_000)
    shot("asleep")
    app.close()

    # The same three, less conveniently scanned, and one that never came
    pilot = Pilot(demo.build("awkward")).wait()
    app, shelf = pilot.app, pilot.app.stack[0]
    look_at(demo.RACER)
    shot("shelf-folded-cover")
    pilot.press(pad.ARRANGE, pad.RIGHT, pad.RIGHT, pad.BACK).run(300).wait()
    shot("flow-folded-cover")
    look_at(demo.SCAN).press(pad.SELECT).wait().press(pad.PAGE_DOWN, pad.PAGE_DOWN).run(900).wait()
    shot("reader-spread")
    look_at(demo.WORDY).press(pad.SELECT).wait(lambda: type(pilot.top).__name__ == "Trouble")
    shot("damaged")
    pilot.home().press(pad.ARRANGE, pad.RIGHT, pad.BACK)
    app.prefs.everything = True
    shelf.stock(app)
    look_at(demo.SEQUEL)
    shot("shelf-gaps")
    pilot.press(pad.SELECT)
    shot("missing")
    app.close()

    for scenario in ("single", "empty", "missing"):
        pilot = Pilot(demo.build(scenario))
        pilot.wait(lambda: pilot.app.worker.done).run(400).wait()
        shot(f"state-{scenario}")
        pilot.app.close()
    if size == "640x480":                       # and how the collection looks on other screens
        for other in list(demo.SCREENS)[1:]:
            pygame.display.set_mode(demo.screen(other))
            pilot = Pilot(demo.build("full")).wait().press(pad.RIGHT).run(9000).wait()
            shot(f"shelf-{other}")
            pilot.app.close()


if __name__ == "__main__":
    main()
