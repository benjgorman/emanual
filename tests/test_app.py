# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Drives the real interface off screen."""

import ast
import os
import re
import time
from dataclasses import replace
from pathlib import Path

import demo
import pygame
import pytest
from pilot import MARK, Pilot

import emanual
from emanual import al, fold, layouts, ocr, pad, reader, screens, shelf, sprites, ui, window
from emanual import app as app_module
from emanual.pad import Pad, find_mapping
from emanual.gallery import FLOW, LARGE, SMALL, TINY, stand
from emanual.platforms import H700_PAD
from emanual.prefs import Place, Prefs
from emanual.ui import Canvas, printable

PACKAGE = Path(emanual.__file__).parent


def snapshot(root):
    return {os.path.join(d, n): os.lstat(os.path.join(d, n))[6:9:2]      # size and modified time
            for d, dirs, files in os.walk(root) for n in dirs + files}


def event(kind, **values):
    return pygame.event.Event(kind, values)


# Finding something to read ----------------------------------------------------------------------------------

def test_every_screen_can_be_reached_and_drawn_without_touching_the_card(pretend, any_screen, pilot):
    before, seen, write = snapshot(pretend.root), set(), pilot.app.canvas.text

    def within_the_screen(text, x, y, *rest, right=False, centre=False, **style):
        wide = write(text, x, y, *rest, right=right, centre=centre, **style)
        left = x - wide if right else x - wide // 2 if centre else x
        assert 0 <= left and left + wide <= pilot.app.canvas.wide, text
        return wide
    pilot.app.canvas.text = within_the_screen
    everything = (pad.UP, pad.DOWN, pad.RIGHT, pad.LEFT, pad.PAGE_DOWN, pad.PAGE_UP, pad.ZOOM_IN, pad.ZOOM_OUT,
                  pad.START, pad.ARRANGE, pad.OVERVIEW, pad.SEARCH, pad.SELECT)

    def go(name, *steps):
        """Start again at one manual on the shelf and take these steps."""
        pilot.home()
        assert pilot.app.stack[0] is home
        home.found, home.place = None, 0
        home.stand_at(pilot.game(name))
        for step in steps:
            press(step)

    def press(action):
        pilot.press(action).wait(lambda: getattr(pilot.top, "view", True) and (
            not isinstance(pilot.top, reader.Studying) or pilot.top.reader.book.words is not None))
        seen.add(type(pilot.top).__name__)

    def explore(name, *steps):
        """Try every button here, and on every new kind of screen that turns up."""
        go(name, *steps)
        for action in everything:
            here, known = pilot.top, set(seen)
            press(action)
            if pilot.top is not here:
                if type(pilot.top).__name__ not in known:
                    explore(name, *steps, action)
                go(name, *steps)
    home, pilot.app.prefs.everything = pilot.top, True
    home.stock(pilot.app)
    explore("Tin Can Rally")
    explore("The Clockwork Orchard", pad.SELECT, pad.SEARCH, pad.DOWN, pad.SELECT, pad.START)
    explore("Tin Can Rally", pad.START, pad.UP)
    explore("Tin Can Rally", pad.ARRANGE, pad.DOWN, pad.DOWN)
    explore(next(game.name for game in pilot.app.games(True) if not game.manual))
    for pilot.app.prefs.layout in ("list", "flow"):
        explore("Tin Can Rally")
    pilot.app.prefs.hold = "left"               # everything over a page has to fit upright as well
    explore("Tin Can Rally", pad.SELECT)
    explore("The Clockwork Orchard", pad.SELECT, pad.SEARCH, pad.DOWN, pad.SELECT, pad.START)
    pilot.app.prefs.present = pilot.app.canvas.present = False
    explore("Tin Can Rally", pad.SELECT)
    assert seen == {"Shelf", "Cupboard", "Arranging", "Keyboard", "About", "Reader", "Pages", "Sheet", "Asking",
                    "Mentions", "Trouble"}
    assert snapshot(pretend.root) == before


@pytest.mark.parametrize("scenario", ["empty", "missing"])
def test_empty_and_missing_cards(tmp_path, scenario):
    pilot = Pilot(demo.build(scenario, str(tmp_path)))
    pilot.press(pad.DOWN, pad.SELECT, pad.START, pad.SEARCH).wait(lambda: pilot.app.worker.done)
    for action in (pad.DOWN, pad.RIGHT, pad.SEARCH, pad.ZOOM_IN, pad.START):
        pilot.press(action)
    assert isinstance(pilot.top, screens.Trouble)
    if scenario == "missing":
        assert isinstance(pilot.top, screens.Lost)
        os.makedirs(os.path.join(pilot.app.platform.root, "roms"))
        pilot.press(pad.SELECT).wait()
        assert pilot.app.library
    pilot.app.close()


# Waiting ----------------------------------------------------------------------------------------------------

def spins(pilot, milliseconds, monkeypatch):
    """How many different spinners are drawn in this time."""
    canvas, steps, was = pilot.app.canvas, set(), pilot.app.canvas.spinner
    monkeypatch.setattr(canvas, "spinner", lambda x, y, step, scale=1: steps.add(step) or was(x, y, step, scale))
    pilot.run(milliseconds)
    monkeypatch.setattr(canvas, "spinner", was)
    return len(steps)


@pytest.mark.parametrize("al", [True, False])
def test_something_moves_until_the_covers_are_on_the_shelf(pretend, monkeypatch, al):
    ready, gate = shelf.Shelf.filled, []
    monkeypatch.setattr(shelf.Shelf, "filled", lambda *a: ready(*a) and bool(gate))
    pilot = Pilot(pretend)
    pilot.app.prefs.present = pilot.app.canvas.present = al
    assert isinstance(pilot.top, screens.Opening)
    pilot.wait(lambda: pilot.app.library)
    assert spins(pilot, 900, monkeypatch) >= 9
    pilot.app.prefs.calm = True
    assert 5 <= spins(pilot, 900, monkeypatch) <= 7     # more slowly, but it doesn't look stuck
    gate.append(True)
    top = pilot.wait().top
    assert top is pilot.app.stack[0] and pilot.app.gallery.get(top.game)
    assert bool(top.line) == al and top.until > pilot.now + 2000        # his welcome waited for the curtain
    pilot.app.close()


def test_the_spinner_turns_while_the_rest_of_manual_loads(pretend, monkeypatch):
    """Before there is an app, or a main loop."""
    Pilot(pretend).app.close()                  # only for its window
    steps, was = set(), Canvas.spinner
    monkeypatch.setattr(window.importlib, "import_module", lambda name: time.sleep(0.6))
    monkeypatch.setattr(Canvas, "spinner", lambda self, x, y, step, scale=1: steps.add(step) or was(self, x, y, step, scale))
    window.load(pretend)
    assert len(steps) >= 5


def test_the_loading_screen_neither_lasts_for_ever_nor_locks_anybody_in(pretend, monkeypatch):
    monkeypatch.setattr(shelf.Shelf, "filled", lambda *_: False)
    pilot = Pilot(pretend)
    pilot.press(pad.SELECT, pad.START, pad.DOWN, pad.SEARCH).wait(lambda: pilot.app.library)
    assert isinstance(pilot.top, screens.Opening) and len(pilot.app.stack) == 2
    pilot.run(screens.Opening.LONGEST + 100)
    assert isinstance(pilot.top, shelf.Shelf)
    pilot.app.close()
    assert not Pilot(pretend).press(pad.BACK).app.running


def test_a_spinner_turns_until_the_real_page_is_there(pilot, monkeypatch):
    drawn, gate = reader.Book.picture, []
    monkeypatch.setattr(reader.Book, "picture", lambda *a: drawn(*a) if gate else None)
    for name, calm in (("Tin Can Rally", False), ("Mudlark!", True)):
        gate.clear()
        pilot.app.prefs.calm = calm
        pilot.top.stand_at(pilot.game(name))
        pilot.wait().press(pad.SELECT)
        steps = spins(pilot, 1000, monkeypatch)
        assert not pilot.top.view and (6 <= steps <= 7 if calm else steps >= 8)
        gate.append(True)
        pilot.wait()
        assert pilot.top.view and not spins(pilot, 200, monkeypatch)
        pilot.press(pad.BACK)


# The shelf --------------------------------------------------------------------------------------------------

def test_one_press_opens_the_manual_in_front_of_you(pilot):
    game = pilot.top.game
    pilot.press(pad.SELECT)
    assert isinstance(pilot.top, reader.Reader) and pilot.top.game == game
    assert pilot.wait().top.view and pilot.press(pad.BACK).top.game == game


def test_covers_are_first_pages_made_once_and_kept(pretend, tmp_path, monkeypatch):
    app = Pilot(replace(pretend, home=str(tmp_path / "config"))).wait().app
    folder = Path(app.prefs.folder, "covers")
    good = [game for game in app.games() if game.name != "Ember Quest II"]
    assert len(list(folder.iterdir())) == len(good)
    app.close()
    spare = folder / "of a manual that has gone.jpg"
    spare.write_bytes(b"old")
    made = []
    monkeypatch.setattr("emanual.pdf.cover", lambda path, *_: made.append(Path(path).stem))
    again = Pilot(app.platform).wait()
    assert set(made) <= {Path(game.manual).stem for game in app.games() if game not in good}
    again.app.gallery.want(good[:8], good[0])
    again.wait(lambda: again.app.gallery.idle)
    assert again.app.gallery.get(good[0]) and max(again.app.gallery.get(good[0], LARGE).get_size()) == 420
    assert not spare.exists() and len(list(folder.iterdir())) == len(good)
    again.app.close()


def test_a_spoiled_cover_is_made_again(pilot):
    app, game = pilot.app, pilot.app.games()[0]
    app.close()
    app.prefs.keep_cover(game.key, game.stamp, b"not a picture")
    again = Pilot(app.platform).wait()
    assert again.app.gallery.get(again.app.games()[0]) and len(app.prefs.cover(game.key, game.stamp)) > 2000
    again.app.close()


@pytest.mark.parametrize("screen", demo.SCREENS)
@pytest.mark.parametrize("size", [(300, 420), (420, 420), (420, 300), (420, 210), (100, 420), (1, 420)])
def test_covers_keep_their_shape_and_fit_the_shelf(size, screen):
    canvas = Canvas()
    canvas.resize(*demo.screen(screen))
    case, rows, flow = (look(None, canvas.wide, canvas.tall) for look in layouts.LAYOUTS.values())
    room = {SMALL: (case.cell - 12, case.floor - case.LIFT), TINY: (68, rows.row - 6),
            FLOW: (flow.gap * 2 - 100, flow.ground - layouts.TOP - 10)}
    rooms = layouts.rooms(canvas.wide, canvas.tall)
    for kind in room:
        wide, tall = stand(size, rooms[kind])
        assert wide <= room[kind][0] and tall <= room[kind][1]
        assert wide / tall == pytest.approx(size[0] / size[1], rel=0.04) or size[0] == 1
    if 0.6 < size[0] / size[1] < 1.6:           # booklets of any ordinary shape are about as big as each other
        wide, tall = stand(size, rooms[SMALL])
        assert 10_000 < wide * tall < 26_000


def test_how_many_covers_there_are_on_a_row():
    """A few more on a television, but not too many: they still have to be nice to look at."""
    seen = {}
    for screen in demo.SCREENS:
        canvas = Canvas()
        canvas.resize(*demo.screen(screen))
        case = layouts.Bookcase(None, canvas.wide, canvas.tall)
        seen[screen] = case.columns, case.deep
    assert seen == {"640x480": (4, 2), "720x480": (5, 2), "720x720": (4, 3), "1024x768": (4, 2), "1280x720": (6, 2)}


@pytest.mark.parametrize("look", shelf.LOOKS)
def test_the_chosen_manual_is_always_in_view(any_screen, pilot, look):
    top, count = pilot.top, len(pilot.top.games)
    pilot.app.prefs.layout = look
    top.stock(pilot.app)
    for action in (pad.UP, pad.LEFT, pad.RIGHT, *[pad.DOWN] * 12, pad.RIGHT, pad.DOWN, pad.UP, pad.ZOOM_IN, pad.ZOOM_OUT,
                   pad.PAGE_DOWN, pad.PAGE_UP, *[pad.UP] * 24):
        pilot.press(action).run(700).wait()
        rect = top.layout.rect(top.cursor, pilot.app)
        assert 0 <= top.cursor < count and layouts.TOP <= rect.top and rect.bottom <= top.layout.bottom
        assert 0 <= rect.left and rect.right <= pilot.app.canvas.wide
    assert top.cursor < layouts.Bookcase(None, *pilot.app.canvas.level).columns


def test_collections_go_round_and_keep_the_manual_you_were_looking_at(pilot):
    pilot.read("Mudlark!").press(pad.PAGE_DOWN).run(600).press(pad.BACK)
    top = pilot.top
    top.stand_at(pilot.game("Tin Can Rally"))
    names = [top.title]
    while len(names) == 1 or top.place:
        pilot.press(pad.PAGE_DOWN)
        names.append(top.title)
        assert top.games and (top.game.name == "Tin Can Rally") == (top.title in ("Super Nintendo", ""))
        if top.title == "Super Nintendo":
            pilot.press(pad.BACK)               # back out of a collection, but not of eManuAL
            assert pilot.app.running and not top.place and top.game.name == "Tin Can Rally"
            pilot.press(*[pad.PAGE_DOWN] * (len(names) - 1))
    assert names[1] == shelf.RECENT and "PlayStation" in names
    assert not pilot.press(pad.BACK).app.running


def test_letters_can_be_jumped_between(pilot):
    top, letters = pilot.top, []
    for _ in range(30):
        letters.append(shelf.initial(top.game))
        pilot.press(pad.ZOOM_IN)
    assert letters == sorted(letters) and len(set(letters)) == len({shelf.initial(game) for game in top.games})
    pilot.press(*[pad.ZOOM_OUT] * 30)
    assert top.cursor == 0


def test_al_can_choose_and_prefers_something_new(pilot):
    top = pilot.top
    for game in top.games[2:]:
        pilot.app.prefs.mark(game.key, Place(1, 0.5, 0.5, 1.0, 14))
    pilot.press(pad.ARRANGE, pad.UP, pad.SELECT)
    assert top.cursor == 1 and top.move == "sit-found" and isinstance(pilot.top, shelf.Shelf)


def choose(pilot, name):
    """Move to a row of the drawer that is open."""
    drawer = pilot.top
    drawer.cursor = [row[2] for row in drawer.rows(pilot.app)].index(name)
    return pilot


def test_the_cupboard_changes_things_and_forgets_only_when_asked_twice(pilot):
    prefs = pilot.app.prefs
    pilot.read("Mudlark!").press(*MARK, pad.BACK, pad.OVERVIEW)
    choose(pilot, "Animation").press(pad.RIGHT)
    choose(pilot, "AL's comments").press(pad.LEFT)
    assert prefs.calm and not prefs.chatty and prefs.present
    choose(pilot, "Forget what I've read").press(pad.SELECT, pad.UP, pad.DOWN, pad.SELECT)
    assert prefs.places
    pilot.press(pad.SELECT)
    assert not prefs.places and not pilot.app.recent()
    assert prefs.bookmarks                      # those were put there on purpose
    pilot.press(pad.PAGE_DOWN)                  # shortcuts still work with it open
    assert isinstance(pilot.top, shelf.Cupboard) and pilot.app.stack[0].place == 1
    assert isinstance(pilot.press(pad.SEARCH).top, screens.Keyboard)


def test_al_can_stay_away_altogether(pilot):
    """Not the same as being quiet: then he is here and says nothing."""
    app, drawn = pilot.app, []
    picture = app.canvas.art.picture
    app.canvas.art.picture = lambda sheet, *rest: drawn.append(sheet) or picture(sheet, *rest)
    pilot.press(pad.OVERVIEW)
    choose(pilot, "AL's comments").press(pad.SELECT, pad.BACK)
    drawn.clear()
    assert pilot.press(pad.RIGHT).app.canvas.cast and "al" in drawn and not pilot.top.line
    pilot.press(pad.OVERVIEW)
    choose(pilot, "AL").press(pad.SELECT)
    assert "AL's comments" not in [row[2] for row in pilot.top.rows(app)]
    drawn.clear()
    pilot.press(pad.BACK, pad.RIGHT, pad.PAGE_DOWN, pad.ARRANGE, pad.BACK, pad.SEARCH, pad.BACK)
    pilot.read("Tin Can Rally").press(pad.ZOOM_IN, *MARK, pad.START, pad.ARRANGE, pad.BACK, pad.OVERVIEW, pad.BACK)
    pilot.press(*[pad.PAGE_DOWN] * 20).run(1500)
    assert "al" not in drawn and not app.canvas.cast and pilot.top.finished
    assert not Prefs(app.prefs.folder).present


def test_everything_works_in_a_version_without_al(pretend, monkeypatch, tmp_path):
    """His folder has a licence of its own, so a fork has to be able to delete it."""
    monkeypatch.setattr(sprites, "CHARACTER", str(tmp_path / "nowhere"))
    for name in ("LINES", "STANDING", "SITTING"):
        monkeypatch.setattr(al, name, {})
    pilot = Pilot(pretend).wait()
    app, canvas, words = pilot.app, pilot.app.canvas, []
    write = canvas.text
    monkeypatch.setattr(canvas, "text", lambda text, *a, **k: words.append(text) or write(text, *a, **k))
    assert app.prefs.present and not canvas.present and canvas.name(20, 28) > 100
    pilot.press(pad.OVERVIEW)
    assert not {"AL", "AL's comments"} & {row[2] for row in pilot.top.rows(app)}
    choose(pilot, "About eManuAL").press(pad.SELECT, *[pad.PAGE_DOWN] * 4)
    assert isinstance(pilot.top, screens.About)
    pilot.press(pad.BACK, pad.BACK, pad.ARRANGE)
    assert "Choose one for me" in [row[2] for row in pilot.top.rows(app)]
    pilot.press(pad.BACK, pad.RIGHT, pad.PAGE_DOWN, pad.SEARCH, pad.BACK)
    app.read(next(game for game in app.games(True) if not game.manual))
    assert isinstance(pilot.run(100).top, screens.Trouble)
    pilot.press(pad.BACK).read("Tin Can Rally")
    pilot.press(pad.ZOOM_IN, *MARK, pad.START, pad.ARRANGE, pad.BACK, pad.OVERVIEW, pad.BACK, pad.SEARCH, pad.BACK)
    pilot.press(*[pad.PAGE_DOWN] * 20).run(1500)
    assert pilot.top.finished
    pilot.press(pad.BACK).run(70_000)           # past his bedtime
    assert not canvas.cast and not pilot.top.line and not [text for text in words if re.search(r"\bAL\b", text)]
    app.close()


def test_somebody_can_say_what_they_have_read(pilot):
    prefs, key = pilot.app.prefs, pilot.game("Velvet Odyssey").key
    prefs.mark(key, Place(40, 0.3, 0.5, 1.5, 96)), prefs.mark("another", Place(3, pages=9))
    pilot.top.stand_at(pilot.game("Velvet Odyssey"))
    pilot.press(pad.OVERVIEW)
    choose(pilot, "This manual")
    states = [(pilot.press(pad.SELECT).top.rows(pilot.app)[0][3], prefs.ribbon(key)) for _ in range(3)]
    assert states == [("Read", False), ("Unread", False), ("Part read", True)]
    assert prefs.places[key].page == 40 and list(prefs.places) == ["another", key]     # nothing was lost
    pilot.press(pad.BACK).top.stand_at(pilot.game("Mothlight"))
    pilot.press(pad.OVERVIEW)
    choose(pilot, "This manual").press(pad.SELECT)
    assert prefs.places[pilot.game("Mothlight").key].finished and list(prefs.places)[0] == "another"


def test_a_ribbon_means_that_there_is_a_page_to_go_back_to(pilot):
    prefs, shown = pilot.app.prefs, pilot.top.progress
    game = pilot.game("The Clockwork Orchard")
    assert shown(pilot.app, game) == (("", False), ("", False)) and not prefs.ribbon(game.key)
    pilot.read(game.name).press(pad.BACK)
    assert shown(pilot.app, game) == (("Opened", False), ("", False)) and not prefs.ribbon(game.key)
    pilot.read(game.name).press(pad.PAGE_DOWN, pad.PAGE_DOWN).run(800).press(pad.BACK)
    assert shown(pilot.app, game) == (("Page 3 of 36", True), ("", False)) and prefs.ribbon(game.key)
    pilot.read(game.name).press(*MARK).run(100)
    assert pilot.top.showing == "mark" and prefs.bookmarks[game.key] == [2]
    pilot.press(pad.PAGE_DOWN).run(800).press(*MARK, pad.BACK)
    assert shown(pilot.app, game) == (("Page 4 of 36", True), ("2 bookmarks", True))
    prefs.mark(game.key, Place(35, pages=36, finished=True))
    assert shown(pilot.app, game)[0] == ("Read", False) and prefs.ribbon(game.key)      # for the bookmarks
    pilot.press(pad.ARRANGE)
    choose(pilot, "Ribbons on covers").press(pad.SELECT)
    assert not prefs.ribbon(game.key) and not Prefs(prefs.folder).ribbons and prefs.bookmarks[game.key] == [2, 3]


def test_bookmarks_can_be_found_again_from_the_pages(pilot):
    prefs, game = pilot.app.prefs, pilot.game("Velvet Odyssey")
    prefs.bookmark(game.key, 30), prefs.bookmark(game.key, 61)
    pilot.read(game.name).press(pad.OVERVIEW).wait()
    stops = [pilot.press(pad.ZOOM_IN).top.cursor for _ in range(3)] + [pilot.press(pad.ZOOM_OUT).top.cursor]
    assert stops == [30, 61, 61, 30]
    assert pilot.press(pad.SELECT).wait().top.view.page == 30
    assert pilot.press(*MARK).app.prefs.bookmarks[game.key] == [61] and pilot.top.showing == "mark"


def test_the_marks_of_older_versions_become_places(tmp_path):
    (tmp_path / "settings.json").write_text('{"bookmarks": {"a.pdf": {"page": 3, "down": 0.2, "across": 0.5, "zoom": 1.0, '
                                            '"pages": 9, "finished": false}}}')
    prefs = Prefs(str(tmp_path))
    assert prefs.places["a.pdf"].page == 3 and not prefs.bookmarks and prefs.ribbon("a.pdf")
    prefs.bookmark("a.pdf", 5)
    again = Prefs(str(tmp_path))
    assert again.places == prefs.places and again.bookmarks == {"a.pdf": [5]}
    for marks, there in (('["opened"]', False), ("[]", False), ('["opened", "bookmark"]', True)):       # until rc.6
        (tmp_path / "settings.json").write_text(f'{{"marks": {marks}}}')
        assert Prefs(str(tmp_path)).ribbons is there


def test_every_way_to_open_and_close_the_drawers(pilot):
    top = pilot.top
    for opens, closes, kind in ((pad.OVERVIEW, pad.OVERVIEW, shelf.Cupboard), (pad.OVERVIEW, pad.BACK, shelf.Cupboard),
                                (pad.START, pad.START, shelf.Cupboard), (pad.ARRANGE, pad.ARRANGE, shelf.Arranging),
                                (pad.ARRANGE, pad.BACK, shelf.Arranging)):
        assert isinstance(pilot.press(opens).top, kind) and pilot.press(closes).top is top
    assert isinstance(pilot.press(pad.OVERVIEW, pad.ARRANGE).top, shelf.Arranging) and len(pilot.app.stack) == 2
    assert isinstance(pilot.press(pad.OVERVIEW).top, shelf.Cupboard) and len(pilot.app.stack) == 2
    assert not pilot.press(pad.BACK, pad.BACK).app.running


def test_the_tools_never_move(pilot):
    """Search, View options and Settings are in the same place whichever drawer is open."""
    canvas, places = pilot.app.canvas, {}
    button, write = canvas.button, canvas.text

    def spot(label, x, y, right=False):
        wide = button(label, x, y, right)
        places[label] = x - wide if right else x, x if right else x + wide
        return wide

    def bar():
        places.clear()
        pilot.picture()
        ends = sorted(places[label] for label in ("A", "B", "X", "Select", "Y"))
        assert [e for e in ends] == [places[label] for label in ("A", "B", "X", "Select", "Y")]     # in this order
        return {label: places[label] for label in ("X", "Select", "Y")}
    canvas.button = spot
    closed = bar()
    assert bar() == closed
    for steps in ((pad.OVERVIEW,), (pad.ARRANGE,)):
        pilot.press(*steps)
        assert bar() == closed, type(pilot.top).__name__
    assert pilot.press(pad.ARRANGE).top is pilot.app.stack[0]
    drawn = []
    canvas.text = lambda text, *a, **k: drawn.append((text, write(text, *a, **k), a[0], k.get("right"))) or drawn[-1][1]
    pilot.press(pad.OVERVIEW).picture()
    done = next(x + wide for text, wide, x, right in drawn if text == "Done")
    assert done + 10 <= closed["X"][0]          # the longest hints still leave a gap before Search


def test_the_layout_changes_at_once_and_is_remembered(pilot):
    top, prefs = pilot.top, pilot.app.prefs
    top.stand_at(pilot.game("Mothlight"))
    for look in ("list", "flow", "shelf", "list", "flow"):
        pilot.press(pad.ARRANGE, pad.RIGHT, pad.BACK).run(300).wait()
        assert prefs.layout == look and type(top.layout) is layouts.LAYOUTS[look] and top.game.name == "Mothlight"
        assert pilot.app.gallery.get(top.game, top.layout.size)
    pilot.app.close()
    again = Pilot(pilot.app.platform).wait()
    assert type(again.top.layout) is layouts.CoverFlow
    again.app.close()


def test_covers_flow_past_and_reduced_motion_goes_straight_there(pilot):
    pilot.app.prefs.layout = "flow"
    pilot.top.stock(pilot.app)
    flow = pilot.wait().top.layout
    pilot.press(pad.RIGHT).run(48)
    assert 0 < flow.at < 1 and pilot.run(900).top.cursor == flow.at == 1
    pilot.app.prefs.calm = True
    assert pilot.press(pad.RIGHT).run(16).top.cursor == flow.at == 2


def test_the_shelf_can_be_arranged_four_ways(pilot):
    top, prefs, titles = pilot.top, pilot.app.prefs, list(pilot.top.games)
    case = top.layout
    prefs.mark(titles[9].key, Place(2)), prefs.mark(titles[5].key, Place(1))
    top.stand_at(titles[7])

    pilot.press(pad.ARRANGE, pad.DOWN, pad.RIGHT, pad.ARRANGE)      # by system, still at the same manual
    systems = [s.folder for s in pilot.app.library.shelves if s.games]
    assert prefs.order == "system" and top.game is titles[7]
    assert top.games == [game for folder in systems for game in titles if game.system == folder]
    assert all(len({top.games[place].system for place in row}) == 1 and len(row) <= case.columns for row in case.rows)
    assert [place for row in case.rows for place in row] == list(range(len(titles)))
    top.stand_at(top.games[0])
    seen = [top.game.system for _ in systems if pilot.press(pad.PAGE_DOWN)]
    assert seen == [*systems[1:], systems[0]] and top.title == top.names[systems[0]]
    row = case.spots[pilot.press(pad.PAGE_DOWN, pad.PAGE_DOWN).run(900).top.cursor][0]
    assert case.y == row * case.pitch           # nothing of the one before is left above it
    pilot.press(pad.PAGE_UP, pad.PAGE_UP)
    assert pilot.press(pad.PAGE_UP).top.game.system == systems[-1]

    pilot.press(pad.ARRANGE, pad.DOWN, pad.RIGHT)
    assert prefs.order == "recent" and top.games[:2] == [titles[5], titles[9]] and top.cursor == 0
    assert top.games[2:] == [game for game in titles if game not in (titles[5], titles[9])]
    for number, game in enumerate(titles):
        game.stamp = game.stamp[0], 1000 + (number * 7) % len(titles)
    pilot.press(pad.RIGHT)
    assert prefs.order == "newest" and [g.stamp[1] for g in top.games] == sorted((g.stamp[1] for g in titles), reverse=True)
    pilot.press(pad.ARRANGE, pad.ZOOM_IN)       # letters would mean nothing here, so it skips a screenful
    assert case.spots[top.cursor] == (2, 0) and case.spots[pilot.press(pad.ZOOM_OUT).top.cursor] == (0, 0)
    pilot.press(pad.ARRANGE, pad.DOWN, pad.LEFT, pad.LEFT, pad.DOWN, pad.DOWN, pad.RIGHT)
    assert prefs.order == "system" and prefs.everything and len(top.games) > len(titles)
    assert Prefs(prefs.folder).order == "system" and Prefs(prefs.folder).everything


def test_nothing_from_the_next_shelf_shows_until_it_moves(pilot):
    top, drawn = pilot.top, []
    top.stand_at(top.games[0])
    pilot.wait().top.layout._draw_cover = lambda canvas, app, place: drawn.append(place)
    pilot.picture()
    assert drawn == list(range(8))
    drawn.clear()
    pilot.press(pad.DOWN, pad.DOWN).run(48)
    assert max(drawn) == 11


def test_up_and_down_keep_to_a_column_past_shorter_shelves(pilot):
    top, case = pilot.top, pilot.top.layout
    pilot.press(pad.ARRANGE, pad.DOWN, pad.RIGHT, pad.ARRANGE)
    short = next(n for n in range(1, len(case.rows) - 1) if len(case.rows[n]) < 4 == len(case.rows[n - 1]) == len(case.rows[n + 1]))
    top.stand_at(top.games[case.rows[short - 1][3]])
    assert case.spots[pilot.press(pad.DOWN).top.cursor] == (short, len(case.rows[short]) - 1)
    assert case.spots[pilot.press(pad.DOWN).top.cursor] == (short + 1, 3)
    top.stand_at(top.games[-1])
    assert pilot.press(pad.DOWN).top.cursor == len(top.games) - 1
    top.stand_at(top.games[0])
    assert pilot.press(pad.UP).top.cursor == 0


def test_games_without_a_manual_explain_how_to_get_one(pilot):
    pilot.app.prefs.everything = True
    nameless = next(g for g in pilot.app.games(True) if not g.manual)
    pilot.app.read(nameless)
    assert isinstance(pilot.press().top, screens.Trouble) and "Scraper" in pilot.top.body


def test_cursor_stays_in_view():
    view = screens.ListScreen(list(range(30)), Canvas())
    for action in (pad.UP, pad.PAGE_DOWN, pad.DOWN, pad.PAGE_UP, *[pad.PAGE_DOWN] * 9, pad.DOWN, pad.UP, *[pad.UP] * 40):
        view.handle(action, None)
        assert view.first <= view.cursor < view.first + view.visible
        assert 0 <= view.first <= 30 - view.visible


def test_searching_for_a_game(pilot):
    pilot.press(pad.SEARCH)
    keyboard = pilot.top
    pilot.press(pad.SELECT)                     # the first key is Q, and nothing has that name
    keyboard.type("q")
    pilot.press(pad.START)
    assert pilot.top is keyboard and keyboard._situation
    keyboard.type("Clear")
    for letter in "turbo":
        keyboard.type(letter)
    pilot.press(pad.START)
    assert [g.name for g in pilot.top.games] == ["Turbo Garden (Japan)", "Turbo Garden (USA)"]
    assert len(pilot.press(pad.BACK).top.games) > 2 and pilot.app.running


def test_every_key_can_be_reached(pilot):
    pilot.press(pad.SEARCH)
    keyboard, typed = pilot.top, ""
    keyboard.LONGEST = 99
    keyboard.row, keyboard.column = 0, 0
    for _ in range(4):
        for _ in range(10):
            pilot.press(pad.SELECT, pad.RIGHT)
        pilot.press(pad.DOWN)
    assert keyboard.text == "".join(keyboard.ROWS)
    pilot.press(pad.SELECT, pad.RIGHT, pad.SELECT, pad.SELECT)
    assert keyboard.text == "".join(keyboard.ROWS)[:-1]
    pilot.press(pad.RIGHT, pad.SELECT)
    assert keyboard.text == ""


# Reading ------------------------------------------------------------------------------------------------------

def test_a_manual_reopens_exactly_where_it_was_left(pretend, tmp_path):
    platform = replace(pretend, home=str(tmp_path / "home"))
    pilot = Pilot(platform).wait().read("The Clockwork Orchard")
    pilot.press(pad.PAGE_DOWN, pad.PAGE_DOWN).run(600).press(pad.ZOOM_IN, pad.ZOOM_IN).hold(pad.DOWN, 900)
    pilot.hold(pad.RIGHT, 700).run(1000)
    view = pilot.top.view
    spot, zoom = view.bookmark(), view.zoom
    assert spot[0] >= 2 and zoom == 1.5 and spot[2] > 0.5
    pilot.app.close()
    again = Pilot(platform).wait()
    assert again.app.unfinished()[0].name == "The Clockwork Orchard"
    view = again.press(pad.SELECT).wait().top.view        # it is the one waiting on the shelf
    assert view.zoom == zoom and view.bookmark() == pytest.approx(spot, abs=0.001)
    again.app.close()


def test_the_bookmark_is_saved_while_reading_too(pilot):
    pilot.read("The Clockwork Orchard").press(pad.PAGE_DOWN).run(6000)
    assert pilot.app.recent()[0][1].page == 1
    assert '"page":1' in Path(pilot.app.prefs.path).read_text()


def test_holding_a_direction_scrolls_smoothly_and_letting_go_stops(pilot):
    pilot.read("The Clockwork Orchard")
    pilot.app.held[pad.DOWN] = pilot.now + 400
    pilot.press(pad.DOWN)
    places = []
    for _ in range(90):
        pilot.run(16)
        places.append(pilot.top.view.y)
    steps = [b - a for a, b in zip(places, places[1:])]
    assert min(steps) >= 0 and max(steps) < 30 and sum(steps[30:]) > 300
    assert all(abs(a - b) < 4 for a, b in zip(steps[30:], steps[31:]))     # no jumps, not even between pages
    pilot.app.held.clear()
    pilot.run(600)
    stopped = pilot.top.view.y
    pilot.run(600)
    assert pilot.top.view.y == stopped


def test_reading_to_the_end_finishes_a_manual(pilot):
    pilot.read("Turbo Garden (Japan)").press(*[pad.PAGE_DOWN] * 13).run(1500)
    assert pilot.app.prefs.places[pilot.top.game.key].finished and pilot.top.showing == "end"
    assert pilot.press(pad.BACK).top.move == "sit-joy"
    assert not pilot.app.unfinished() and pilot.app.recent()
    assert pilot.read("Turbo Garden (Japan)").top.view.page == 0       # so it starts from the front again


def test_the_view_button_goes_round_three_views(pilot):
    pilot.read("The Clockwork Orchard")
    seen = [pilot.press(pad.SELECT).top.view.zoom for _ in range(6)]
    assert seen == [0.0, 2.0, 1.0] * 2
    pilot.press(pad.ZOOM_IN, pad.SELECT, pad.SELECT, pad.SELECT)       # and remembers how close was comfortable
    assert pilot.top.view.zoom == 1.25


def test_whole_pages_are_turned_with_the_d_pad(pilot):
    pilot.read("The Clockwork Orchard").press(pad.SELECT, pad.RIGHT).run(600).press(pad.DOWN).run(600)
    assert pilot.top.view.page == 2
    pilot.press(pad.LEFT).run(600)
    assert pilot.top.view.page == 1


def test_only_nearby_pages_are_ever_in_memory(pilot):
    pilot.read("Velvet Odyssey").press(pad.ZOOM_IN, pad.ZOOM_IN, pad.ZOOM_IN)
    for _ in range(12):
        pilot.press(pad.PAGE_DOWN).wait()
        kept = pilot.top.book._pages._made.values()
        assert sum(cost for _, cost in kept) <= reader.Book.sharp(9999, 9999)[0] ** 2 * 4 * 5
    assert len({key[0] for key in pilot.top.book._pages.keys()}) < 12


def test_choosing_a_page_from_the_overview(pilot):
    pilot.read("Velvet Odyssey").press(pad.OVERVIEW).wait()
    pilot.press(pad.PAGE_DOWN, pad.RIGHT, pad.DOWN).wait().press(pad.SELECT).wait()
    assert isinstance(pilot.top, reader.Reader) and pilot.top.view.page == 16


def test_options_over_the_page_apply_at_once(pilot):
    pilot.read("Velvet Odyssey").run(4000)
    before = pilot.picture()
    pilot.press(pad.ARRANGE, pad.LEFT, pad.RIGHT, pad.DOWN, pad.DOWN, pad.RIGHT, pad.DOWN, pad.SELECT, pad.DOWN, pad.RIGHT,
                pad.RIGHT, pad.DOWN, pad.SELECT).run(1200).wait()
    assert (pilot.app.prefs.paper, pilot.app.prefs.pace) == ("warm", "quick")
    assert pilot.top.view.page == 2 and pilot.app.prefs.bookmarks[pilot.top.game.key] == [2]
    pilot.press(*[pad.PAGE_UP] * 2).run(2500).wait()
    assert pilot.picture().get_at((639, 400)) != before.get_at((639, 400))


def test_moving_about_in_the_options_does_not_scroll_the_page(pilot):
    pilot.read("Velvet Odyssey").press(pad.ARRANGE)
    pilot.hold(pad.DOWN, 1500)
    assert pilot.top.reader.view.y == 0


def test_the_buttons_over_a_page(pilot):
    """X searches, as it does at the collection. Select has the view options, and Start says what every button does."""
    page, prefs = pilot.read("The Clockwork Orchard").run(5000).top, pilot.app.prefs
    for steps in ((), (pad.ARRANGE,), (pad.OVERVIEW,)):         # from the page, and from what opens over it
        assert isinstance(pilot.press(*steps, pad.SEARCH).wait().top, reader.Asking)
        assert pilot.press(pad.BACK).top is page
    assert pilot.press(pad.ARRANGE, pad.ARRANGE).top is page and not page.showing
    assert pilot.press(*MARK).top is page and page.showing == "mark" and prefs.bookmarks[page.game.key] == [0]
    assert not pilot.press(*MARK).app.prefs.bookmarks.get(page.game.key)
    assert isinstance(pilot.press(pad.OVERVIEW).wait().press(pad.ARRANGE).top, reader.Sheet)
    assert pilot.press(pad.START).top is page and page.showing == "keys"


@pytest.mark.parametrize("hold", ["level", "left"])
def test_start_shows_every_button_until_it_is_pressed_again_or_somebody_reads(pilot, monkeypatch, hold):
    pilot.app.prefs.hold = hold
    page, canvas = pilot.read("The Clockwork Orchard").run(5000).top, pilot.app.canvas
    drawn, button = [], canvas.button
    monkeypatch.setattr(canvas, "button", lambda label, *a, **k: drawn.append(label) or button(label, *a, **k))
    pilot.press(pad.START).run(6000)
    drawn.clear()
    pilot.picture()
    assert sorted(drawn) == sorted(["A", "B", "X", "Y", "Start", "Select", "L1 R1", "L2 R2", "D-pad"])
    pilot.press(pad.START).run(100)
    assert not page.showing
    pilot.press(pad.START).hold(pad.DOWN, 600)
    assert not page.showing and page.view.y
    pilot.press(pad.START).run(13_000)
    assert not page.showing


def test_the_page_is_left_alone_while_it_is_being_read(pilot, monkeypatch):
    """The controls show when a manual opens. They go as soon as anyone starts to read, or by themselves."""
    pilot.read("The Clockwork Orchard")
    canvas, over = pilot.app.canvas, []
    for name in ("text", "pixels", "panel", "bubble", "al", "icon", "backdrop", "glow", "button"):
        was = getattr(canvas, name)
        monkeypatch.setattr(canvas, name, lambda *a, was=was, name=name, **k: over.append(name) or was(*a, **k))

    def seen():
        over.clear()
        pilot.picture()
        return set(over)
    assert {"button", "al"} <= seen()
    pilot.hold(pad.DOWN, 600)
    assert not seen()
    pilot.run(200).press(pad.PAGE_DOWN).run(100)
    assert seen() == {"panel", "pixels"}        # the page number, for a moment
    pilot.run(1500)
    assert not seen()
    pilot.press(pad.ZOOM_IN).run(100)
    assert "al" in seen()
    pilot.run(3500)
    assert not seen()
    pilot.press(pad.BACK).read("The Clockwork Orchard")
    assert "button" in seen()
    pilot.run(4000)
    assert not seen()


def test_only_the_front_of_a_folded_out_cover_stands_on_the_shelf(pilot):
    """The booklet was scanned open and face down, so its front is the right-hand half."""
    app, folded = pilot.app, pilot.game("Compass Cove")
    pilot.top.stand_at(folded)
    small, large = pilot.wait().app.gallery.get(folded), app.gallery.get(folded, LARGE)
    assert app.gallery.front(folded) == pytest.approx(0.5, abs=0.03)
    assert small.get_width() < small.get_height() and large.get_width() > large.get_height()
    front = large.subsurface((large.get_width() // 2, 0, large.get_width() // 2, large.get_height()))
    there, here = pygame.transform.average_color(small), pygame.transform.average_color(front)
    assert all(abs(a - b) < 12 for a, b in zip(there, here))
    wide, tall = pilot.read("Compass Cove").top.view.sizes[0]
    assert wide > tall                          # reading it, the back is still there
    for name in ("Paper Express", "Pocket Harbour", "Mudlark!"):       # these really are this shape
        pilot.home().top.stand_at(pilot.game(name))
        assert pilot.wait().app.gallery.get(pilot.game(name)) and not app.gallery.front(pilot.game(name))


def test_how_a_front_cover_is_recognised():
    square, upright = [1.0] * 9 + [2.0, 0.6], [0.69] * 6 + [1.37]
    assert fold.usual(square) == 1.0 and fold.usual(upright) == 0.69
    assert fold.usual([1.3, 1.4]) is None and fold.usual([0.6, 1.0, 1.5, 2.0]) is None     # too few, or no agreement
    assert fold.front(2.0, 1.0, None) == 0.5 and fold.front(1.38, 0.69, None) == 0.5
    assert fold.front(1.38, 0.69, 0.49) == 0.49 and fold.front(2.68, None, 0.51) == 0.51
    assert fold.front(1.33, 1.33, None) == fold.front(1.33, None, None) == 0       # Game Boy booklets are wide
    assert fold.front(1.78, 1.0, None) == 0     # and so are ones made for a screen
    assert fold.front(1.0, 0.5, 0.5) == fold.front(3.4, 1.0, 0.5) == 0

    def cover(edge):
        return b"".join(bytes([200, 40, 40]) if x < edge else bytes([20, 40, 160]) for _ in range(fold.DOWN)
                        for x in range(fold.ACROSS))
    assert fold.seam(cover(80)) == pytest.approx(0.5, abs=0.02)
    assert fold.seam(cover(40)) is None and fold.seam(bytes(fold.ACROSS * fold.DOWN * 3)) is None


def test_the_shape_of_a_kept_cover_is_read_from_its_header(pilot):
    prefs, game = pilot.app.prefs, pilot.game("Compass Cove")
    wide, tall = pygame.image.load(prefs._cover(game.key, game.stamp)).get_size()
    assert prefs.cover_shape(game.key, game.stamp) == pytest.approx(wide / tall)
    assert fold.shape(b"") is None and fold.shape(b"\xff\xd8\xff") is None and fold.shape(b"not a picture at all") is None


def test_a_cover_grows_from_the_shelf_to_the_page(pilot):
    top = pilot.top
    start = top.layout.rect(top.cursor, pilot.app)
    pilot.press(pad.SELECT).run(16)
    opening = pilot.top
    assert opening.shelf == start and opening.cover and not opening.view
    pilot.run(reader.GROW - 64)
    assert not opening.view and pilot.wait().top.view and opening.behind is None


def test_searching_the_words_of_a_manual(pilot):
    pilot.read("The Clockwork Orchard").press(pad.SEARCH).wait()
    for letter in "password":
        pilot.top.type(letter)
    assert pilot.top.results[1][0][0] == "Page 4"
    pilot.press(pad.START, pad.DOWN)
    page = pilot.top.rows[1].page
    pilot.press(pad.SELECT)
    assert isinstance(pilot.top, reader.Reader) and pilot.top.view.page == page > 3
    assert pilot.press(pad.SEARCH).wait().top.text == "password"        # ready to look for the next one


def test_pictures_with_no_words_in_them_are_explained(pilot, monkeypatch):
    monkeypatch.setattr(ocr, "read", lambda *_: "")
    pilot.read("Mothlight").press(pad.SEARCH).wait()
    assert isinstance(pilot.top, screens.Trouble) and pilot.top.situation == "pictures"
    assert isinstance(pilot.press(pad.BACK).top, reader.Reader)


def test_a_damaged_manual_is_explained(pilot):
    pilot.app.read(pilot.game("Ember Quest II"))
    pilot.wait(lambda: isinstance(pilot.top, screens.Trouble))
    assert "damaged" in pilot.top.body and pilot.press(pad.BACK).app.running
    assert not pilot.app.recent()


def test_reduced_motion_moves_pages_without_gliding(pilot):
    pilot.app.prefs.calm = True
    pilot.read("The Clockwork Orchard").press(pad.PAGE_DOWN).run(16)
    assert pilot.top.view.page == 1 and not pilot.top.view.moving


# Other screens --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("screen, zoom, canvas", [
    ((640, 480), 1, (640, 480)), ((720, 480), 1, (720, 480)), ((720, 720), 1, (720, 720)), ((800, 480), 1, (800, 480)),
    ((1024, 768), 1.5, (683, 512)), ((1280, 720), 1.5, (853, 480)), ((1920, 1080), 2, (960, 540)), ((320, 240), 1, (640, 480))])
def test_everything_is_drawn_with_all_the_pixels_there_are(screen, zoom, canvas):
    drawn = Canvas()
    drawn.resize(*screen)
    assert (drawn.zoom, drawn.level) == (zoom, canvas) and drawn.unit == 2 * zoom
    assert drawn.surface.get_size() == (screen if screen[0] >= 640 else (640, 480))
    drawn.turn("left")
    assert (drawn.wide, drawn.tall) == canvas[::-1] and drawn.level == canvas
    assert drawn.surface.get_size() == (screen[::-1] if screen[0] >= 640 else (480, 640))


def test_no_part_of_a_screen_is_left_black(any_screen, pilot):
    wide, tall = any_screen.get_size()
    any_screen.fill((255, 0, 255))
    pilot.app.draw(any_screen, pilot.now)
    edges = [(x, y) for x in (0, wide // 2, wide - 1) for y in (0, tall // 2, tall - 1)]
    assert not {tuple(any_screen.get_at(spot))[:3] for spot in edges} & {(0, 0, 0), (255, 0, 255)}


@pytest.mark.parametrize("look, size", [*zip(shelf.LOOKS, (SMALL, TINY, FLOW))])
def test_covers_and_pages_are_never_enlarged(any_screen, pilot, look, size):
    """This is what made them blurred on a television."""
    app, game = pilot.app, pilot.game("The Clockwork Orchard")
    app.prefs.layout = look
    pilot.top.stock(app)
    pilot.top.stand_at(game)
    cover = pilot.wait().app.gallery.get(game, size)
    pixels = cover.size if size == FLOW else cover.get_size()
    room = stand(pixels, app.gallery._rooms[size])
    assert pixels == pytest.approx([side * app.canvas.zoom for side in room], abs=2)
    kept = pygame.image.load(app.prefs._cover(game.key, game.stamp)).get_size()
    assert pixels[0] <= kept[0] and pixels[1] <= kept[1]
    view = pilot.press(pad.SELECT).wait().top.view
    page, _, _, wide, tall = view.visible()[0]
    assert wide == any_screen.get_width() and pilot.top.book.picture(page, wide, tall).get_size() == (wide, tall)


def test_a_television_can_be_plugged_in_at_any_moment(pilot):
    app, shelf_ = pilot.app, pilot.top
    chosen = pilot.press(*[pad.DOWN] * 3, pad.RIGHT).run(600).wait().top.game

    def plug(*size):
        pilot.window = pygame.display.set_mode(size)
        pilot.wait()
        assert app.canvas.screen == size and app.gallery._zoom == app.canvas.zoom
    try:
        plug(1280, 720)
        assert shelf_.game is chosen and shelf_.layout.columns == 6
        rect = shelf_.layout.rect(shelf_.cursor, app)
        assert layouts.TOP <= rect.top and rect.bottom <= shelf_.layout.bottom
        pilot.read("The Clockwork Orchard").press(pad.PAGE_DOWN, pad.PAGE_DOWN).run(600).wait()
        page = pilot.top.view.page
        plug(640, 480)
        assert pilot.top.view.page == page and (pilot.top.view.wide, pilot.top.view.tall) == (640, 480)
        pilot.press(pad.ARRANGE, pad.DOWN, pad.RIGHT)           # and with the handheld held upright
        plug(1280, 720)
        assert app.canvas.turned == "left" and (shelf_.wide, shelf_.tall) == app.canvas.level == (853, 480)
        view = pilot.top.reader.view
        assert view.page == page and (view.wide, view.tall) == (720, 1280)
        pilot.press(pad.BACK).app.push(screens.About(app))
        plug(640, 480)
        assert pilot.home().top.layout.columns == 4 and not app.canvas.turned
        app.read(chosen)                        # its cover has only just left the shelf
        pilot.run(16)
        plug(720, 720)
        assert pilot.top.view.wide == 720
    finally:
        pygame.display.set_mode((640, 480))


def test_als_feet_never_cover_what_the_buttons_do(any_screen, pilot):
    pilot.read("The Clockwork Orchard").press(pad.START)
    canvas, labels, write = pilot.app.canvas, [], pilot.app.canvas.text

    def remember(text, x, y, *rest, **style):
        labels.append((x, y, write(text, x, y, *rest, **style)))
        return labels[-1][2]
    canvas.text = remember
    pilot.picture()
    left, ground = canvas.cast[1] / canvas.zoom, canvas.tall - canvas.foot - 32
    assert not [1 for x, y, wide in labels if ground < y < ground + 30 and x + wide > left]


# Held upright ---------------------------------------------------------------------------------------------------

def test_a_page_can_be_read_with_the_handheld_held_upright(pilot):
    app, canvas = pilot.app, pilot.app.canvas
    pilot.top.stand_at(pilot.game("The Clockwork Orchard"))
    pilot.press(pad.SELECT).wait().press(pad.PAGE_DOWN).run(600).press(pad.ARRANGE, pad.DOWN)
    page = pilot.top.reader.view.page
    seen = []
    for _ in range(3):
        pilot.press(pad.RIGHT).wait()
        view = pilot.top.reader.view
        seen.append((canvas.turned, canvas.surface.get_size(), (view.wide, view.tall)))
        assert view.page == page and view.boxes[page][0] == view.wide
    assert seen == [("left", (480, 640), (480, 640)), ("right", (480, 640), (480, 640)), ("", (640, 480), (640, 480))]
    pilot.press(pad.RIGHT, pad.BACK)
    assert canvas.turned == "left" and Prefs(app.prefs.folder).hold == "left"
    assert not pilot.press(pad.BACK).app.canvas.turned          # the shelf is always level
    assert pilot.press(pad.SELECT).app.canvas.turned == "left" and pilot.wait().top.view.tall == 640
    pilot.press(pad.OVERVIEW).wait().press(pad.DOWN)
    assert pilot.top.cursor == page + pilot.top.columns and pilot.top.columns == 4


def test_the_picture_and_the_d_pad_turn_the_same_way(pilot):
    """Whatever is at the top of the page must be where up points, however the handheld is held."""
    app, canvas = pilot.app, pilot.app.canvas
    keys = {"up": pygame.K_UP, "down": pygame.K_DOWN, "left": pygame.K_LEFT, "right": pygame.K_RIGHT}
    middle = {"up": (320, 4), "down": (320, 476), "left": (4, 240), "right": (636, 240)}        # of the display
    pilot.read("The Clockwork Orchard")
    for hold in ("level", "left", "right"):
        app.prefs.hold = hold
        app.orient()
        canvas.surface.fill((0, 0, 0))
        canvas.box((0, 0, canvas.wide, 12), ui.BLUE)
        canvas.box((canvas.wide - 12, 0, 12, canvas.tall), ui.MINT)
        window.show(canvas, pilot.window)
        for name, spot in middle.items():
            (action, _), = [(was, down) for was, down in app.actions(event(pygame.KEYDOWN, key=keys[name], mod=0))]
            means = app_module.TURNED.get(canvas.turned, {}).get(action, action)
            colour = tuple(pilot.window.get_at(spot))[:3]
            assert (colour == ui.BLUE) == (means == pad.UP) and (colour == ui.MINT) == (means == pad.RIGHT), (hold, name)


def test_a_direction_that_is_held_while_turning_lets_go(pilot):
    app = pilot.read("The Clockwork Orchard").press(pad.ARRANGE, pad.DOWN).app
    app.handle(event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0), pilot.now)
    assert app.canvas.turned == "left" and not app.held
    app.handle(event(pygame.KEYUP, key=pygame.K_RIGHT, mod=0), pilot.now)
    assert not app.held and app.prefs.hold == "left"
    app.handle(event(pygame.KEYDOWN, key=pygame.K_LEFT, mod=0), pilot.now)       # which points down now
    assert pilot.top.cursor == 2 and set(app.held) == {pad.DOWN}


# Controls -------------------------------------------------------------------------------------------------------

def test_rg35xx_h_buttons(pilot):
    app = pilot.app
    app.pads[0] = Pad(H700_PAD)
    down, axis = pygame.JOYBUTTONDOWN, pygame.JOYAXISMOTION
    expected = {3: pad.SELECT, 4: pad.BACK, 5: pad.OVERVIEW, 6: pad.SEARCH, 7: pad.PAGE_UP, 8: pad.PAGE_DOWN, 9: pad.ARRANGE,
                13: pad.ZOOM_OUT, 14: pad.ZOOM_IN, 10: pad.START, 11: pad.MENU}
    for button, action in expected.items():
        assert app.actions(event(down, instance_id=0, button=button)) == [(action, True)]
    hat = [app.actions(event(pygame.JOYHATMOTION, instance_id=0, hat=0, value=v)) for v in ((0, 1), (0, -1), (0, 0))]
    assert hat == [[(pad.UP, True)], [(pad.UP, False), (pad.DOWN, True)], [(pad.DOWN, False)]]
    assert app.actions(event(axis, instance_id=0, axis=1, value=0.9)) == [(pad.DOWN, True)]
    assert app.actions(event(axis, instance_id=0, axis=1, value=0.1)) == [(pad.DOWN, False)]


def test_select_still_arranges_when_it_is_also_the_menu_key(pilot):
    app = pilot.app
    app.pads[0] = Pad({**H700_PAD, "hotkey": ("button", 9, 1)})
    press = lambda button: app.handle(event(pygame.JOYBUTTONDOWN, instance_id=0, button=button), 0)
    press(9)
    assert isinstance(pilot.top, shelf.Arranging) and app.running
    press(10)
    assert not app.running


def test_holding_a_direction_repeats_on_the_shelf(pilot):
    app, right = pilot.app, event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0)
    app.handle(right, 0)
    app.update(300)
    assert pilot.top.cursor == 1
    app.update(400), app.update(530)
    assert pilot.top.cursor == 3
    app.handle(event(pygame.KEYUP, key=pygame.K_RIGHT, mod=0), 540)
    app.update(5000)
    assert pilot.top.cursor == 3


def test_firmware_shortcuts_exit_and_keep_the_bookmark(pilot):
    pilot.read("The Clockwork Orchard").press(pad.PAGE_DOWN).run(600)
    app = pilot.app
    app.pads[0] = Pad(H700_PAD)
    app.handle(event(pygame.JOYBUTTONDOWN, instance_id=0, button=11), 0)
    assert app.running
    app.handle(event(pygame.JOYBUTTONDOWN, instance_id=0, button=10), 0)
    assert not app.running
    app.close()
    assert next(iter(app.prefs.places.values())).page == 1
    app.running = True
    app.handle(event(pygame.KEYDOWN, key=pygame.K_F4, mod=pygame.KMOD_LALT), 0)
    assert not app.running


def test_button_map_comes_from_the_firmware(tmp_path):
    guid, name = "19000000010000000100000000010000", "Anbernic RG35XX-H Controller"
    config = tmp_path / "es_input.cfg"
    config.write_text(f"""<inputList><inputConfig type="joystick" deviceName="{name}" deviceGUID="{guid}">
        <input name="a" type="button" id="3" value="1" code="304"/></inputConfig></inputList>""")
    found = find_mapping([str(tmp_path / "none"), str(config)], guid[:4] + "c3ea" + guid[8:], name)
    assert found == {"a": ("button", 3, 1)} and find_mapping([str(config)], "03" * 16, "Unknown") is None


# Presentation ---------------------------------------------------------------------------------------------------

def luminance(colour):
    parts = [c / 255 for c in colour]
    parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]


@pytest.mark.parametrize("ink, paper", [
    *((ink, paper) for ink in (ui.TEXT, ui.DIM, ui.MINT, ui.BLUE, ui.LAVENDER)
      for paper in (ui.NIGHT, ui.DUSK, ui.WALL, ui.WAINSCOT, ui.PANEL, ui.PANEL_LIT, ui.INK)),
    *((ink, paper) for ink in (ui.TEXT, ui.DIM, ui.MINT, ui.BLUE) for paper in (ui.CHOSEN, ui.CHOSEN_LIT)),
    *((ink, paper) for ink in (ui.TEXT, ui.DIM) for paper in (ui.FLOOR, (56, 40, 110), ui.blend((176, 150, 232), ui.DUSK, 0.9))),
    (ui.TEXT, (62, 45, 108)), *((ui.INK, key) for key in ui.KEYS.values()), (ui.INK, ui.MINT), (ui.INK, ui.BLUE), (ui.INK, ui.LAVENDER)])
def test_text_contrast_meets_wcag_aaa(ink, paper):
    light, dark = sorted((luminance(ink), luminance(paper)), reverse=True)
    assert (light + 0.05) / (dark + 0.05) >= 7


def test_tinted_paper_stays_readable():
    for tint in reader.TINT.values():
        assert (luminance(tint) + 0.05) / 0.05 >= 7


def test_awkward_names_are_drawn():
    canvas = Canvas()
    for name in ("bad\udcff\x00\n", "\u6771\u4eac" * 40, "", "x" * 300):
        assert canvas.width(canvas.fit(name, 200)) <= 200
        canvas.text(name, 0, 20)
        assert all(canvas.width(line) <= 200 for line in canvas.wrap(name, 200))
    assert printable("a\x00b") == "a?b"


# Promises -------------------------------------------------------------------------------------------------------

def test_only_the_settings_are_written_and_only_poppler_and_tesseract_are_started():
    changes = {"remove", "unlink", "rename", "replace", "rmdir", "removedirs", "mkdir", "makedirs",
               "truncate", "chmod", "chown", "link", "symlink", "utime", "system", "write", "popen", "startfile"}
    for path in PACKAGE.glob("*.py"):
        settings, poppler = path.name == "prefs.py", path.name == "pdf.py"
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                banned = {"socket", "urllib", "http", "requests", "subprocess", "shutil", "ssl", "tempfile"}
                assert not {n.split(".")[0] for n in names} & (banned - ({"subprocess"} if poppler else set())), path
            if not isinstance(node, ast.Call):
                continue
            if isinstance(node.func, ast.Name) and node.func.id == "open":
                mode = node.args[1].value if len(node.args) > 1 else "r"
                assert mode in ("r", "rb") or settings and mode == "wb", path
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) \
                    and node.func.value.id == "os":
                allowed = {"makedirs", "replace", "remove"} if settings else set()
                assert node.func.attr not in changes - allowed, (path, node.func.attr)
            if poppler and isinstance(node.func, ast.Name) and node.func.id == "run":
                assert node.args[0].elts[0].value in ("pdfinfo", "pdftoppm", "pdftotext")
            if isinstance(node.func, ast.Attribute) and node.func.attr == "run" and ast.unparse(node.func) == "pdf.run":
                assert path.name == "ocr.py" and node.args[0].elts[0].id == "program"
    assert {Path(program).name for program in ocr.PROGRAMS} == {"tesseract"}


def test_firmware_paths_live_only_in_platforms():
    for path in PACKAGE.glob("*.py"):
        if path.name != "platforms.py":
            text = path.read_text()
            assert "/userdata" not in text and "/usr/share" not in text, path


def test_reading_and_drawing_are_kept_apart():
    """The parts that read the card must work, and be testable, without a screen."""
    for name in ("platforms", "systems", "library", "loader", "pdf", "search", "fold", "prefs", "view", "book", "ocr",
                 "worker", "al"):
        assert "pygame" not in (PACKAGE / f"{name}.py").read_text(), name
