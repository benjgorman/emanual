# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import pytest

from emanual.view import CLOSE, GAP, LADDER, PAGE, WIDTH, View

BOOKLET = [(400, 600)] * 10
MIXED = [(400, 600), (800, 600), (600, 200), (400, 600)]


def test_pages_fit_the_width_and_follow_one_another():
    view = View(MIXED)
    assert view.boxes == [(640, 960), (640, 480), (640, 213), (640, 960)]
    assert view.visible() == [(0, 0, 0, 640, 960)]
    view.nudge(0, 600)
    view.arrive()
    assert view.visible() == [(0, 0, -600, 640, 960), (1, 0, 360 + GAP, 640, 480)]
    assert not view.roam


@pytest.mark.parametrize("sizes", [BOOKLET, MIXED, [(900, 100)], [(100, 900)]])
@pytest.mark.parametrize("zoom", LADDER)
def test_there_is_always_a_page_on_screen_and_never_a_way_past_the_ends(sizes, zoom):
    view = View(sizes, zoom)
    for right, down in ((0, -99999), (99999, 0), (0, 700), (-99999, 0), (0, 99999)):
        view.nudge(right, down)
        view.arrive()
        boxes = view.visible()
        assert boxes and 0 <= view.page < len(sizes)
        page, left, top, wide, tall = boxes[-1]
        if len(sizes) == 1:
            assert (top <= 0 and top + tall >= 480) or abs(top + tall / 2 - 240) <= 1
            assert (left <= 0 and left + wide >= 640) or abs(left + wide / 2 - 320) <= 1
    assert view.at_end and view.page == len(sizes) - 1


def test_whole_page_shows_one_whole_page():
    view = View(BOOKLET)
    view.place(4, 0.8, 0.5)
    view.set_zoom(PAGE)
    assert view.visible() == [(4, 160, 0, 320, 480)]
    view.turn(1)
    view.arrive()
    assert view.visible() == [(5, 160, 0, 320, 480)]


def test_zooming_keeps_the_middle_of_the_screen_where_it_was():
    view = View(BOOKLET)
    view.place(3, 0.4, 0.5)
    for zoom in (1.25, 4.0, 2.0, WIDTH):
        view.set_zoom(zoom)
        page, down, across = view.bookmark()
        assert page == 3 and down == pytest.approx(0.4, abs=0.002) and across == pytest.approx(0.5, abs=0.002)
    view.set_zoom(PAGE)
    view.set_zoom(CLOSE)                        # a look at the whole page does not lose the place
    assert view.bookmark()[1] == pytest.approx(0.4, abs=0.002)
    view.set_zoom(PAGE)
    view.turn(1)
    view.set_zoom(CLOSE)
    assert view.bookmark()[0] == 4


def test_the_zoom_buttons_stop_at_both_ends():
    view = View(BOOKLET)
    assert not View(BOOKLET, PAGE).step_zoom(-1) and view.step_zoom(-1) and view.zoom == PAGE
    while view.step_zoom(1):
        pass
    assert view.zoom == LADDER[-1]


def test_a_bookmark_fits_any_zoom():
    view = View(BOOKLET, CLOSE)
    view.place(6, 0.3, 0.7)
    other = View(BOOKLET, CLOSE)
    other.place(*view.bookmark())
    assert (other.x, other.y) == pytest.approx((view.x, view.y))
    other.place(99, 0.5, 0.5)                   # the manual was replaced with a shorter one
    assert other.page == 9


def test_movement_eases_and_then_stops():
    view = View(BOOKLET)
    view.nudge(0, 200)
    places = [view.y]
    while view.settle(16):
        places.append(view.y)
    steps = [b - a for a, b in zip(places, places[1:])]
    assert view.y == 200 and all(a >= b > 0 for a, b in zip(steps, steps[1:-1])) and len(steps) > 10
    view.nudge(0, 200)
    assert view.settle(16, still=True) and view.y == 400 and not view.moving


def test_far_away_pages_are_reached_quickly():
    view = View([(400, 600)] * 200)
    view.go(150)
    assert view.bound_for == 150 and abs(view.y - view.to_y) <= 240
    view.turn(-1)
    assert view.bound_for == 149


def test_turning_past_the_last_page_shows_the_rest_of_it():
    view = View(BOOKLET)
    view.go(9)
    view.arrive()
    assert not view.at_end
    view.turn(1)
    view.arrive()
    assert view.at_end and view.page == 9


@pytest.mark.parametrize("zoom", [PAGE, WIDTH, CLOSE])
def test_turning_the_handheld_keeps_the_same_words_in_the_middle(zoom):
    view = View(BOOKLET, zoom)
    view.place(4, 0.6, 0.5)
    down = view.bookmark()[1]
    for wide, tall in ((480, 640), (640, 480)):
        view.resize(wide, tall)
        assert view.page == 4 and view.boxes[0][0] == (round(wide * zoom) or min(wide, round(tall * 400 / 600)))
        assert view.bookmark()[1] == pytest.approx(0.5 if zoom == PAGE else down, abs=0.01)
