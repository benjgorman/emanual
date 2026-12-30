# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import json

import pytest

from emanual import search
from emanual.library import Game
from emanual.prefs import Place, Prefs

PAGES = ["Welcome", "To jump, press A. Jump again to climb.", "Nothing here", "Caf\u00e9 of the JUMPING beans"]


def test_words_are_found_whatever_their_case_or_accents():
    found = search.find(PAGES, "jump")
    assert [(m.page, m.count, m.found) for m in found] == [(1, 2, "jump"), (3, 1, "JUMP")]
    assert (found[0].before, found[0].after) == ("To ", ", press A. Jump again to climb.")
    assert [m.page for m in search.find(PAGES, "  cafe   OF ")] == [3]
    assert search.find(PAGES, " ") == search.find(PAGES, "zebra") == []


def test_long_surroundings_are_cut_between_words():
    text = "one two three four five six seven eight nine ten jump one two three four five six seven eight nine ten"
    match, = search.find([text], "jump", 20)
    assert match.before == "\u2026eight nine ten " and match.after == " one two three four\u2026"
    assert search.clip("abcdefghij", lambda t: len(t) < 5) == ""
    assert search.clip("short", lambda t: True, True) == "short"


def test_lines_are_joined_and_split_words_mended():
    assert search.flow("Never leave the cart-\nridge in  the\n\nsun. Player-\nOne") == "Never leave the cartridge in the sun. Player- One"


def test_specks_on_a_scan_are_swept_up():
    assert search.swept("| Toggle Name _ Girder \u2014 = Rotate / + Control Pad, & \u201cjump\u201d .") == \
        "Toggle Name Girder Rotate / + Control Pad, & \u201cjump\u201d"


def test_a_stamp_is_not_a_page_of_text():
    assert search.usable("word " * 20)
    assert not any(map(search.usable, ("", "Scanned by someone", "." * 200, "\ue001\ue002" * 99, "a1 " + "\u25a1#\x03" * 200)))


def test_titles_need_every_word_and_prefer_the_start():
    games = [Game(name, "snes") for name in ("Super Leek", "The Leek Super", "Leek", "\u00c9clair")]
    assert [g.name for g in search.titles(games, "leek")] == ["Leek", "The Leek Super", "Super Leek"]
    assert [g.name for g in search.titles(games, "su le")] == ["The Leek Super", "Super Leek"]
    assert [g.name for g in search.titles(games, "ecl")] == ["\u00c9clair"] and not search.titles(games, "")


# What is remembered -------------------------------------------------------------------------------------

def test_everything_survives_a_restart(tmp_path):
    prefs = Prefs(str(tmp_path / "home"))
    prefs.calm, prefs.chatty, prefs.everything, prefs.paper, prefs.pace = True, False, True, "warm", "quick"
    prefs.order = "newest"
    place = Place(4, 0.25, 0.5, 2.0, 30, True)
    prefs.mark("a", place), prefs.mark("b", Place()), prefs.mark("a", place)
    again = Prefs(str(tmp_path / "home"))
    assert (again.calm, again.chatty, again.everything, again.paper, again.pace) == (True, False, True, "warm", "quick")
    assert again.order == "newest"
    assert list(again.places) == ["a", "b"] and again.places["a"] == place
    again.forget()
    assert not Prefs(str(tmp_path / "home")).places


@pytest.mark.parametrize("text", ["", "[]", "{", '{"paper": 3, "bookmarks": [1]}',
                                  '{"bookmarks": {"a": {"page": "x"}, "b": null, "c": {}}}'])
def test_damaged_settings_start_again(tmp_path, text):
    (tmp_path / "settings.json").write_text(text)
    prefs = Prefs(str(tmp_path))
    assert not prefs.places and prefs.paper == "original" and prefs.chatty


def test_words_are_kept_until_the_manual_changes(tmp_path):
    prefs = Prefs(str(tmp_path))
    read = {0: "Welcome", 2: "", 9: "Caf\u00e9"}
    prefs.remember("a", (10, 20), read)
    assert Prefs(str(tmp_path)).recall("a", (10, 20)) == read
    assert prefs.recall("a", (10, 21)) is None and prefs.recall("b", (10, 20)) is None
    kept, = (tmp_path / "text").iterdir()
    assert json.loads(kept.read_text(encoding="utf-8"))["read"] == {"1": "Welcome", "3": "", "10": "Caf\u00e9"}
    kept.write_text('{"manual": "a", "stamp": [10, 20], "pages": []}')      # from before scans could be read
    assert prefs.recall("a", (10, 20)) is None


def test_nowhere_to_save_is_not_a_problem(tmp_path):
    (tmp_path / "file").touch()
    for folder in ("", str(tmp_path / "file" / "inside")):
        prefs = Prefs(folder)
        prefs.mark("a", Place(3))
        prefs.remember("a", (1, 1), {0: "x"})
        assert not prefs.saved and prefs.places["a"].page == 3 and prefs.recall("a", (1, 1)) is None
