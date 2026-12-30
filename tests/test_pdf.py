# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""These run the real Poppler, on manuals written by dev/makepdf.py."""

import io

import makepdf
import pygame
import pytest

from emanual import pdf
from emanual.loader import Job


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    folder = tmp_path_factory.mktemp("a folder with spaces")
    makepdf.typeset(folder / "text.pdf", "Lantern (Two)", 5)
    makepdf.typeset(folder / "turned.pdf", "Turned", 2, extra="/Rotate 90 ")
    makepdf.typeset(folder / "cropped.pdf", "Cropped", 2, extra="/CropBox [0 0 200 300] ")
    makepdf.scanned(folder / "scan.pdf", "Scan", 3, height=300)
    makepdf.scanned(folder / "spread.pdf", "Spread", 5, height=300, spreads=True)
    (folder / "damaged.pdf").write_bytes(b"%PDF-1.4\nnothing else")
    (folder / "empty.pdf").touch()
    return folder


def test_shapes(folder):
    assert pdf.sizes(str(folder / "text.pdf")) == [(396, 612)] * 5
    assert pdf.sizes(str(folder / "text.pdf"), 1) == [(396, 612)]
    assert pdf.sizes(str(folder / "turned.pdf")) == [(612, 396)] * 2
    spread = pdf.sizes(str(folder / "spread.pdf"))
    assert spread[0][0] < spread[0][1] and spread[1][0] > spread[1][1]


@pytest.mark.parametrize("name, wide, tall", [("text", 640, 989), ("text", 93, 144), ("scan", 640, 989),
                                              ("turned", 640, 414), ("cropped", 640, 960)])
def test_pages_come_out_at_exactly_the_size_asked_for(folder, name, wide, tall):
    found = pdf.picture(str(folder / f"{name}.pdf"), 2, wide, tall)
    assert found[:2] == (wide, tall) and len(found[2]) == wide * tall * 3
    assert len(set(bytes(found[2]))) > 1


@pytest.mark.parametrize("name, size", [("text", (272, 420)), ("scan", (272, 420)), ("turned", (420, 272)),
                                        ("cropped", (280, 420))])
def test_covers_are_the_whole_first_page_and_nothing_else(folder, name, size):
    picture = pygame.image.load(io.BytesIO(pdf.cover(str(folder / f"{name}.pdf"), 420)), "cover.jpg")
    assert max(picture.get_size()) == 420 and picture.get_size() == pytest.approx(size, abs=1)


def test_no_cover_is_better_than_a_broken_one(folder):
    assert all(pdf.cover(str(folder / f"{name}.pdf"), 420) is None for name in ("damaged", "empty", "gone"))
    job = Job()
    job.cancel()
    assert pdf.cover(str(folder / "text.pdf"), 420, job) is None


def test_cropped_pages_use_the_part_that_is_meant_to_be_seen(folder):
    assert pdf.sizes(str(folder / "cropped.pdf"))[0] == (200, 300)


def test_words(folder):
    pages = pdf.words(str(folder / "text.pdf"))
    assert len(pages) == 5 and "Lantern (Two)" in " ".join(pages[0].split()) and "Controls" in pages[4]
    assert not "".join(pdf.words(str(folder / "scan.pdf"))).strip()


@pytest.mark.parametrize("name", ["damaged.pdf", "empty.pdf", "gone.pdf"])
def test_unreadable_manuals_are_explained(folder, name):
    with pytest.raises(pdf.Unreadable, match="damaged"):
        pdf.sizes(str(folder / name))
    assert pdf.picture(str(folder / name), 1, 100, 100) is None
    assert pdf.words(str(folder / name)) == [""]


def test_a_password_and_a_missing_tool_are_explained(monkeypatch):
    monkeypatch.setattr(pdf, "run", lambda *_: (1, b"", b"Command Line Error: Incorrect password\n"))
    with pytest.raises(pdf.Unreadable, match="password"):
        pdf.sizes("locked.pdf")
    monkeypatch.undo()
    monkeypatch.setitem(pdf.QUIET, "PATH", "")
    with pytest.raises(pdf.Unreadable, match="could not be started"):
        pdf.run(["pdfinfo-that-does-not-exist"])


def test_odd_page_sizes_borrow_a_sensible_shape(monkeypatch):
    said = b"Pages:           3\nPage    1 size: 0 x 0 pts\nPage    1 rot:  0\nPage    3 size: 300 x 400 pts (x)\n" \
           b"Page    3 rot:  270\n"
    monkeypatch.setattr(pdf, "run", lambda *_: (0, said, b""))
    assert pdf.sizes("x.pdf") == [pdf.TYPICAL, pdf.TYPICAL, (400, 300)]


def test_a_page_can_be_abandoned(folder):
    job = Job()
    job.cancel()
    assert pdf.picture(str(folder / "text.pdf"), 1, 2000, 3000, job) is None
