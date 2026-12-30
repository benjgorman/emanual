# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""AL himself: his lines, his moves and his manners."""

from pathlib import Path

import pygame
import pytest

from emanual import al, pad, reader, systems
from emanual.app import BEDTIME
from emanual.sprites import Actor, Art
from emanual.ui import BODY, BUBBLE_TEXT, SMALL, Canvas

PACKAGE = Path(al.__file__).parent
FACTS = {"system": "PlayStation Portable", "page": "128"}
STANDING = {"reading", "error", "missing", "empty", "damaged", "pictures"}
BESIDE_A_NAME = {"system", "recent"}         # the name of the collection stays on show


@pytest.mark.parametrize("screen", [(640, 480), (1280, 720)])
def test_every_line_fits_its_bubble(screen):
    canvas = Canvas()
    canvas.resize(*screen)
    for situation, lines in al.LINES.items():
        for line in lines:
            text = line.format(**FACTS)
            if situation in STANDING:
                assert len(canvas.wrap(text, 520 - 24, BODY)) == 1, text
            if situation not in STANDING or situation == "reading":     # he says these in both places
                assert canvas.width(text, SMALL) <= min(BUBBLE_TEXT, 490), text


def test_what_he_says_stays_clear_of_the_name(any_screen, pilot, monkeypatch):
    canvas, shelf, ends, starts = pilot.app.canvas, pilot.top, [], []
    name, bubble = canvas.name, canvas.bubble
    monkeypatch.setattr(canvas, "name", lambda x, *a, **k: ends.append(x + name(x, *a, **k)))
    monkeypatch.setattr(canvas, "bubble", lambda line, rect, *a: starts.append(rect[0]) or bubble(line, rect, *a))
    seen = 0
    for shelf.line in (line for lines in al.LINES.values() for line in lines if "{" not in line):
        ends.clear(), starts.clear()
        shelf._draw_top(canvas)
        seen += len(ends)
        assert not ends or ends[0] + 20 <= starts[0], shelf.line
    assert seen > 50                            # and it is only hidden behind the longest


def test_no_name_is_cut_short_to_make_room_for_a_line(any_screen, pilot, monkeypatch):
    app, shelf, canvas, asked, widths = pilot.app, pilot.top, pilot.app.canvas, [], []
    monkeypatch.setattr(app.script, "line", lambda situation, fits, **facts: asked.append(fits) or "")
    monkeypatch.setattr(canvas, "heading", lambda text, x, y, width: widths.append(width))
    for name in sorted({"Recently read", *(system.name for system in systems.builtin().values())}):
        monkeypatch.setattr(type(shelf), "title", name)
        shelf.say(app, "system", system=name)
        for text in (line.format(system=name, page="128") for lines in al.LINES.values() for line in lines):
            if asked[-1](text):
                shelf.line = text
                shelf._draw_top(canvas)
                assert widths[-1] >= canvas.heading_width(name), (name, text)
    assert len(widths) > 500


def test_there_is_something_to_say_beside_every_collection():
    canvas, script = Canvas(), al.Script(3)
    for name in ("Super Nintendo", "Recently read", "PC Engine CD", "PlayStation", "Mega Drive"):
        room = 476 - canvas.heading_width(name)
        for situation in ("system", "recent", "found"):
            assert script.line(situation, lambda text: canvas.width(text, SMALL) <= room, system=name), (name, room)


def test_every_situation_has_lines_and_a_picture():
    moves = Art().moves
    assert {*al.STANDING.values(), *al.SITTING.values(), "study", "hop", "sit-hop", "doze", "asleep", "sit-doze", "sit-asleep"} <= moves.keys()
    assert {*al.STANDING, *al.SITTING} <= al.LINES.keys()
    assert all(len(set(lines)) == len(lines) >= 2 for lines in al.LINES.values())
    assert all(any(not al.needs(line) for line in lines) for name, lines in al.LINES.items())


def test_lines_do_not_repeat_until_all_are_used():
    script = al.Script(1)
    lines = [script.line("admire") for _ in al.LINES["admire"]]
    assert sorted(lines) == sorted(al.LINES["admire"]) and script.line("nonsense") == ""
    assert all("{" not in script.line("system") for _ in range(20))


def test_a_long_system_name_never_overflows():
    width, script = Canvas().width, al.Script(2)
    for _ in range(20):
        line = script.line("system", lambda text: width(text, SMALL) <= BUBBLE_TEXT, system="Neo Geo Pocket Color " * 3)
        assert line and width(line, SMALL) <= BUBBLE_TEXT


def test_reduced_motion_holds_one_picture():
    actor = Actor(Art().moves)
    actor.still = True
    for move in actor.moves:
        actor.play(move, 0)
        actor.perform("hop", 0)
        assert len({actor.look(now) for now in range(0, 8000, 50)}) == 1, move


def test_animation_redraws_only_al(any_screen, pilot):
    pilot.run(2000)
    canvas = pilot.app.canvas
    x, y, scale = canvas.cast[1:]
    area = pygame.Rect(x, y - 20 * scale, 44 * scale, 60 * scale)

    def rest():
        copy = canvas.surface.copy()
        copy.fill((0, 0, 0), area)
        return pygame.image.tobytes(copy, "RGB")
    first, moved = rest(), 0
    for now in range(pilot.now, pilot.now + 8000, 50):
        moved += pilot.app.animate(now)
        assert rest() == first
    assert 0 < moved < 120


def test_he_nods_off_and_wakes_when_someone_comes_back(pilot):
    pilot.run(BEDTIME - 1000)
    assert not pilot.app.asleep
    pilot.run(8000)
    assert pilot.app.asleep and pilot.app.shown[0] in {frame[0] for frame in pilot.app.actor.moves["sit-asleep"]}
    pilot.press(pad.DOWN)
    assert not pilot.app.asleep


def test_he_only_speaks_now_and_then_and_can_be_asked_not_to(pilot):
    top = pilot.run(10_000).top
    assert not top.line                         # the welcome has been and gone
    pilot.press(pad.RIGHT, pad.DOWN, pad.LEFT).run(1000)
    assert not top.line
    while not top.line:                         # but he can't help himself when somebody lingers
        assert pilot.run(1000).now < 60_000
    assert top.line in al.LINES["admire"] and pilot.now > 45_000
    pilot.press(pad.PAGE_DOWN)
    assert not top.line
    pilot.run(20_000).press(pad.PAGE_DOWN)
    assert top.line
    pilot.app.prefs.chatty, said = False, []
    pilot.app.canvas.bubble = lambda *_: said.append(1)
    pilot.run(6000)
    said.clear()
    pilot.press(pad.OVERVIEW, pad.START, pad.BACK, pad.PAGE_DOWN, pad.SEARCH, pad.BACK)
    pilot.read("Turbo Garden (USA)").run(200).press(pad.ZOOM_IN, pad.START, pad.ARRANGE, pad.BACK, pad.OVERVIEW)
    pilot.home().run(20_000)
    assert not said


def test_he_leaves_people_to_read(pilot, monkeypatch):
    assert pilot.app.canvas.cast
    with monkeypatch.context() as held:         # however quick this computer is, the page isn't ready yet
        held.setattr(reader.Reader, "_try_to_open", lambda *_: False)
        pilot.press(pad.SELECT)
        for _ in range(30):                     # from the first frame of the cover opening
            assert not pilot.run(48).app.canvas.cast
    assert pilot.wait().app.canvas.cast         # he comes with the buttons, and goes with them
    assert not pilot.run(5000).app.canvas.cast
    pilot.press(pad.ARRANGE)
    assert pilot.app.canvas.cast                # unless he's asked for
    assert not pilot.press(pad.BACK).app.canvas.cast


def test_he_notices_when_a_manual_goes_back(pilot):
    first = pilot.read("Turbo Garden (USA)").press(pad.BACK).top.line
    assert first in al.LINES["first"]
    pilot.read("Turbo Garden (USA)").press(pad.PAGE_DOWN).run(600).press(pad.BACK)
    assert pilot.top.line == first              # and not every single time


def test_he_does_not_celebrate_a_missing_manual(pilot):
    pilot.read("Turbo Garden (USA)").press(pad.BACK)
    assert pilot.app.actor.once == "sit-hop"
    pilot.app.read(next(game for game in pilot.app.games(True) if not game.manual))
    pilot.run(16)
    assert pilot.app.shown[0] in {frame[0] for frame in pilot.app.actor.moves["offended"]}


def test_every_situation_is_used_somewhere():
    source = "".join((PACKAGE / f"{name}.py").read_text() for name in ("screens", "shelf", "reader", "app"))
    assert {name for name in al.LINES if f'"{name}"' not in source} == set()
