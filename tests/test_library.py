# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import os

import pytest

from emanual.library import Game, fold, tidy


def test_the_manual_in_the_game_list_is_used(card):
    card.add("roms/snes/a.sfc"), card.add("roms/snes/b.sfc"), card.add("roms/snes/c.sfc")
    card.add("roms/snes/manuals/one.pdf"), card.add("roms/snes/manuals/two.pdf")
    card.list("snes", "<path>./a.sfc</path><name>Apple &amp; Pear</name><manual>./manuals/one.pdf</manual>",
              "<path>./b.sfc</path><name>Bean</name><manual>/userdata/roms/snes/manuals/two.pdf</manual>",
              "<path>./c.sfc</path><name>Carrot</name><manual>./manuals/gone.pdf</manual>")
    shelf, = card.scan().shelves
    assert [(g.name, os.path.basename(g.manual)) for g in shelf.games] == [("Apple & Pear", "one.pdf"), ("Bean", "two.pdf")]
    assert [g.name for g in shelf.missing] == ["Carrot"]
    assert shelf.games[0].key == "roms/snes/manuals/one.pdf"        # still right if the card is mounted elsewhere


@pytest.mark.parametrize("place", ["manuals/Turnip (USA)-manual.pdf", "manuals/Turnip (USA).pdf",
                                   "manuals/turnip (usa)-MANUAL.PDF", "media/manuals/Turnip (USA).pdf"])
def test_a_manual_named_after_the_game_is_found_without_a_list(card, place):
    card.add("roms/snes/Turnip (USA).sfc"), card.add(f"roms/snes/{place}")
    game, = card.scan().games()
    assert (game.name, game.file) == ("Turnip", "Turnip (USA)")


def test_a_manual_without_a_game_is_still_listed(card):
    card.add("roms/snes/manuals/Lost_Property, The (Europe)-manual.pdf")
    assert [g.name for g in card.scan().games()] == ["The Lost Property"]


def test_games_without_manuals_are_only_listed_when_asked_for(card):
    card.add("roms/snes/a.sfc"), card.add("roms/snes/b.sfc"), card.add("roms/snes/manuals/b.pdf")
    library = card.scan()
    assert [g.name for g in library.games()] == ["b"]
    assert [g.name for g in library.games(True)] == ["a", "b"]


def test_newly_scraped_details_count_only_while_they_match_the_list(card):
    card.add("roms/snes/a.sfc"), card.add("roms/snes/manuals/fresh.pdf")
    size = card.list("snes", "<path>./a.sfc</path><name>Old name</name>").stat().st_size
    waiting = "system/configs/emulationstation/recovery/snes/a.xml"
    entry = "<game><path>./a.sfc</path><name>New name</name><manual>./manuals/fresh.pdf</manual></game>"
    card.add(waiting, f'<gameList parentHash="{size}">{entry}</gameList>')
    assert [g.name for g in card.scan().games()] == ["New name"]
    card.add(waiting, f'<gameList parentHash="{size + 1}">{entry}</gameList>')
    assert [g.name for g in card.scan().shelves[0].missing] == ["Old name"]


def test_versions_are_told_apart_and_discs_share_one_entry(card):
    for file in ("Leek (USA)", "Leek (Japan)"):
        card.add(f"roms/snes/{file}.sfc"), card.add(f"roms/snes/manuals/{file}.pdf")
    card.add("roms/psx/manuals/Long.pdf")
    for disc in (1, 2):
        card.add(f"roms/psx/Long (Disc {disc}).chd")
    card.list("psx", *(f"<path>./Long (Disc {d}).chd</path><name>Long</name><manual>./manuals/Long.pdf</manual>"
                       for d in (1, 2)))
    assert [g.name for g in card.scan().games()] == ["Leek (Japan)", "Leek (USA)", "Long"]


def test_links_empty_files_and_other_formats_are_left_alone(card):
    outside = card.root.parent / "outside.pdf"
    outside.write_text("elsewhere")
    folder = card.add("roms/snes/manuals/real.pdf").parent
    (folder / "link.pdf").symlink_to(outside)
    (folder / "loop").symlink_to(folder)
    (folder / "empty.pdf").touch()
    card.add("roms/snes/manuals/comic.cbz"), card.add("roms/snes/manuals/._real.pdf")
    assert [g.file for g in card.scan().games()] == ["real"]


def test_a_damaged_list_keeps_what_could_be_read(card):
    card.add("roms/snes/a.sfc"), card.add("roms/snes/manuals/a.pdf")
    card.add("roms/snes/gamelist.xml", "<gameList><game><path>./a.sfc</path><name>Apple</name></game><game><pa")
    assert [g.name for g in card.scan().games()] == ["Apple"]


def test_deleted_games_and_hidden_games_are_not_missing_a_manual(card):
    card.add("roms/snes/b.sfc")
    card.list("snes", "<path>./a.sfc</path><name>Deleted</name>", "<path>./b.sfc</path><hidden>true</hidden>")
    assert not card.scan().shelves


def test_order_ignores_articles_accents_and_case(card):
    for name in ("The Zebra", "\u00c9clair", "apple", "A Bear"):
        card.add(f"roms/snes/manuals/{name}.pdf")
    assert [g.name for g in card.scan().games()] == ["apple", "A Bear", "\u00c9clair", "The Zebra"]


def test_titles():
    assert tidy("Some_Game (USA) [!]") == "Some Game" and tidy("(USA)") == "(USA)"
    for text in ("\u00c9clair \ufb01g \u0130stanbul \u00df", "\u6771\u4eac", ""):
        assert len(fold(text)) == len(text)
    assert Game("a", "b") != Game("a", "b")
