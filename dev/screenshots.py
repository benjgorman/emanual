# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Draw every screen without a window and save it as a PNG.

    python dev/screenshots.py [folder]         default: docs/screenshots
"""

import random
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import demo
import makepdf
import pygame
from pilot import MARK, Pilot

from emanual import ocr, pad
from emanual.book import Book
from emanual.prefs import Place

MOVES = ("idle", "search", "found", "over", "read", "study", "offended", "asleep")


class Reading:
    """Stands in for Tesseract and stops at chosen pages, so that the pictures always come out the same."""

    def __init__(self, name: str, pages: int):
        self.pages, self.gate = makepdf.chapters(name, pages, 1), threading.Semaphore(0)

    def read(self, path: str, page: int, shape: tuple, job) -> str | None:
        while not self.gate.acquire(timeout=0.005):
            if job.cancelled:
                return None
        return " ".join(self.pages[(page - 1) % len(self.pages)][1])


def main() -> None:
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/screenshots")
    target.mkdir(parents=True, exist_ok=True)
    pilot = Pilot(demo.build("full"))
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

    def write(text: str) -> None:
        for letter in text:
            pilot.top.type(letter)
        pilot.wait()

    if app.canvas.present:
        al_alone()
    pilot.wait()

    # Some history, so that the collection looks loved.
    for name, place in (("Mudlark!", Place(7, 0.5, 0.5, 1.0, 8, True)), ("Pocket Harbour", Place(11, 0.2, 0.5, 1.0, 20)),
                        ("Brass Falcon", Place(15, 0.9, 0.5, 1.0, 16, True)),
                        ("Velvet Odyssey", Place(40, 0.3, 0.5, 1.5, 96)),
                        ("Captain Marrow's Long Way Home", Place(3, 0.5, 0.5, 2.0, 13)),
                        ("Lanterns of Saltmarsh", Place(8, 0.24, 0.5, 1.0, 28))):
        app.prefs.mark(pilot.game(name).key, place)
    for name, page in (("Lanterns of Saltmarsh", 5), ("Lanterns of Saltmarsh", 11), ("Mudlark!", 3)):
        app.prefs.bookmark(pilot.game(name).key, page)

    # The shelf
    shelf.welcome(app)
    pilot.run(300).wait()
    shot("shelf-welcome-back")
    pilot.run(9000)
    shot("shelf")
    pilot.press(pad.DOWN).run(64)
    shot("shelf-moving")
    pilot.run(16_000).press(pad.PAGE_DOWN).run(300).wait()
    shot("shelf-recent")
    pilot.run(16_000).press(*[pad.PAGE_DOWN] * 5).run(16_000).press(pad.PAGE_UP).run(300).wait()
    shot("shelf-system")
    pilot.press(pad.BACK, pad.ARRANGE, pad.UP, pad.SELECT).run(900).wait()
    shot("shelf-suggestion")
    pilot.press(pad.OVERVIEW).run(300)
    shot("cupboard")
    pilot.press(pad.UP, pad.SELECT)
    shot("about")
    pilot.press(pad.BACK, pad.BACK, pad.ARRANGE, pad.DOWN, pad.RIGHT).run(300).wait()
    shot("arrange")
    pilot.press(pad.BACK, pad.PAGE_DOWN).run(9000).wait()
    shot("shelf-by-system")
    pilot.press(pad.ARRANGE, pad.DOWN, pad.LEFT, pad.BACK)

    # The other two layouts
    look_at("Lanterns of Saltmarsh").press(pad.ARRANGE, pad.RIGHT, pad.BACK).run(9000).wait()
    shot("list")
    pilot.press(pad.ARRANGE, pad.RIGHT, pad.BACK).run(300).wait()
    shot("flow")
    pilot.press(pad.RIGHT).run(64)
    shot("flow-moving")
    look_at("Compass Cove")
    shot("flow-folded-cover")
    pilot.press(pad.OVERVIEW, pad.DOWN, pad.DOWN, pad.SELECT, pad.BACK).run(300)
    shot("flow-without-al")
    pilot.press(pad.OVERVIEW, pad.DOWN, pad.DOWN, pad.SELECT, pad.BACK, pad.ARRANGE, pad.RIGHT, pad.BACK)
    look_at("Compass Cove")
    shot("shelf-folded-cover")
    pilot.press(pad.SEARCH)
    write("tur")
    shot("search-titles")
    pilot.press(pad.START).run(300).wait()
    shot("search-found")

    # A manual
    reading = Reading("Lanterns of Saltmarsh", 28)
    ocr.read = reading.read
    drawn, Book.picture = Book.picture, lambda *_: None     # it is far quicker here than on a handheld
    look_at("Lanterns of Saltmarsh").press(pad.SELECT).run(200)
    shot("opening")
    Book.picture = drawn
    pilot.wait().run(300).wait()
    shot("reader")
    pilot.press(pad.PAGE_DOWN).run(300).wait()
    shot("reader-page-turn")
    pilot.press(*MARK).run(200)
    shot("reader-bookmark")
    pilot.press(*MARK, pad.PAGE_UP).run(700)
    pilot.hold(pad.DOWN, 1800).run(1500).wait()
    shot("reader-between-pages")
    pilot.press(pad.PAGE_UP).run(700).press(pad.ZOOM_IN, pad.ZOOM_IN).run(300).wait()
    shot("reader-zoomed")
    pilot.press(pad.SELECT, pad.SELECT).run(300).wait()
    shot("reader-whole-page")
    pilot.press(pad.SELECT, pad.SELECT).run(800).press(pad.START).run(300).wait()
    shot("reader-buttons")
    pilot.press(pad.ARRANGE, pad.DOWN).run(300).wait()
    shot("options")
    pilot.press(pad.BACK, pad.OVERVIEW).wait()
    shot("pages")
    book = app.stack[-1].reader.book
    pilot.press(pad.BACK, pad.SEARCH).wait(lambda: book.progress)
    for letter in "jump":
        pilot.top.type(letter)
    pilot.press(pad.START).run(300)
    shot("scan-waiting")
    pilot.press(pad.BACK, pad.START)
    reading.gate.release(10)
    pilot.wait(lambda: book.progress == (11, 28) and pilot.top.rows)
    shot("scan-results")
    pilot.press(pad.BACK)
    shot("scan-search")
    reading.gate.release(999)
    look_at("Lanterns of Saltmarsh").press(pad.SELECT).wait().press(pad.ARRANGE, pad.DOWN, pad.RIGHT).run(300).wait()
    upright("upright-options")
    pilot.press(pad.START).run(300)
    upright("upright-buttons")
    pilot.press(pad.START).run(5000).wait()
    upright("upright")
    pilot.press(pad.OVERVIEW).wait()
    upright("upright-pages")
    pilot.press(pad.BACK, pad.ARRANGE, pad.DOWN, pad.LEFT)
    look_at("Captain Marrow's Long Way Home").press(pad.SELECT).wait().press(pad.SELECT, pad.SELECT).run(900).wait()
    shot("reader-spread")
    look_at("The Clockwork Orchard").press(pad.SELECT).wait().run(300).wait()
    shot("reader-cover")
    pilot.press(pad.SEARCH).wait()
    write("lantern")
    shot("search-manual")
    pilot.press(pad.START)
    shot("search-results")
    pilot.press(pad.SELECT).run(600).press(*[pad.PAGE_DOWN] * 40).run(1500).wait()
    shot("reader-finished")
    pilot.press(pad.BACK).run(400).wait()
    shot("shelf-finished")

    # Trouble
    app.prefs.everything = True
    shelf.stock(app)
    look_at(next(game.name for game in app.games(True) if not game.manual))
    shot("shelf-gaps")
    pilot.press(pad.SELECT)
    shot("missing")
    look_at("Ember Quest II").press(pad.SELECT).wait(lambda: type(pilot.top).__name__ == "Trouble")
    shot("damaged")
    app.prefs.everything = False
    shelf.stock(app)
    look_at("Mothlight").run(70_000)
    shot("asleep")
    app.close()

    for scenario in ("single", "empty", "missing"):
        pilot = Pilot(demo.build(scenario))
        pilot.wait(lambda: pilot.app.worker.done).run(400).wait()
        shot(f"state-{scenario}")
        pilot.app.close()


if __name__ == "__main__":
    main()
