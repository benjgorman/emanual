# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Writes small PDFs of invented manuals, so that eManuAL can be tried without anyone's real ones.

typeset() makes a manual with real text. scanned() makes one the way most retro manuals are:
photographs of pages, with no words in them at all.
"""

from __future__ import annotations

import io
import os
import random
import subprocess
import tempfile
import textwrap
import zlib
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import covers
import pygame

PAGE = 396, 612                                 # half a sheet of US letter, folded and stapled
FONTS = Path(__file__).resolve().parent.parent / "emanual" / "fonts"

# (heading, paragraphs). {name} is the game, {hero} and {place} are invented for it.
CHAPTERS = [
    ("Welcome", ["Thank you for choosing {name}. Please read this booklet carefully before you begin, and keep "
                 "it somewhere safe. You will want it when you reach {place}.",
                 "Never touch the connectors, and never leave the cartridge in the sun. It does not like the sun."]),
    ("The story so far", ["For a hundred years the lanterns of {place} have burned without rest. Last night, one "
                          "by one, they went out.", "Only {hero} remembers the old road to the lighthouse, and the "
                          "road is not what it was. Something has been digging."]),
    ("Getting started", ["Insert the game and turn on the power. When the title appears, press Start. Choose New "
                         "Journey to begin, or Continue if you wrote down a password.",
                         "Up to three journeys can be kept at once. To erase one, hold Select on the title screen."]),
    ("Controls", ["D-pad: walk, climb and swim. Tap twice in the same direction to run.",
                  "A button: jump. Hold it for longer to jump higher.", "B button: use the lantern, or throw what "
                  "you are carrying.", "L and R: look around without moving. Start: pause and open the map."]),
    ("How to jump", ["Jumping is the first thing to learn and the last thing to master. Run first, then jump at the "
                     "very edge.", "If you touch a wall while falling, jump again to spring away from it. Two walls "
                     "close together can be climbed this way."]),
    ("The screen", ["The hearts at the top show your health. The flame shows how much oil is left in your lantern.",
                    "When the flame turns blue there is a secret nearby. Stand still and listen."]),
    ("Items", ["Oil flask: refills the lantern. Brass key: opens one door, then breaks.",
               "Warm bread: restores two hearts. Old map: shows rooms you have not visited yet.",
               "Moon coin: collect fifty for an extra life. Shopkeepers in {place} will also take them."]),
    ("Enemies", ["Mudlarks are slow, but they never travel alone. Jump over the first and deal with the second.",
                 "Gloomwings only attack in the dark. Keep the lantern lit and they will leave you alone.",
                 "The Warden cannot be hurt from the front. Wait for the bell."]),
    ("Saving your journey", ["Rest at any lighthouse to save. You will also be given a password of twelve letters. "
                             "Write it in the back of this booklet.", "The password remembers your items, your "
                             "coins and which lanterns you have lit."]),
    ("Hints", ["Stuck in the flooded library? The water level follows the clock.",
               "The shopkeeper gives better prices to anyone carrying bread.",
               "{hero} can hold a breath for exactly twenty seconds. Count them."]),
    ("Trouble?", ["If nothing appears, turn off the power and make sure the game is pushed all the way in.",
                  "Before you blame the controller, check that it is plugged into the first socket."]),
    ("Notes", ["_" * 44] * 9),
]
HEROES = ("Wren", "Tobias Quill", "Captain Marrow", "Isolde", "Pip", "Old Fennick")
PLACES = ("Saltmarsh", "the Hollow Coast", "Upper Brindle", "Candlewick", "the Ninth Harbour")


class Pdf:
    """The least that makes a valid file: a catalogue, pages, and the things they show."""

    def __init__(self) -> None:
        self.objects: list[bytes] = [b"", b""]              # 1 is the catalogue, 2 the list of pages
        self.pages: list[int] = []

    def add(self, body: bytes) -> int:
        self.objects.append(body)
        return len(self.objects)

    def stream(self, data: bytes, extra: str = "", packed: bool = False) -> int:
        if not packed:
            data, extra = zlib.compress(data), extra + " /Filter /FlateDecode"
        return self.add(f"<< /Length {len(data)}{extra} >>\nstream\n".encode() + data + b"\nendstream")

    def page(self, size: tuple[float, float], content: int, resources: str, extra: str = "") -> None:
        self.pages.append(self.add(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size[0]} {size[1]}] {extra}"
                                   f"/Contents {content} 0 R /Resources << {resources} >> >>".encode()))

    def save(self, path: Path) -> Path:
        self.objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
        kids = " ".join(f"{n} 0 R" for n in self.pages)
        self.objects[1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(self.pages)} >>".encode()
        out, places = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
        for number, body in enumerate(self.objects, 1):
            places.append(len(out))
            out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
        start = len(out)
        out += f"xref\n0 {len(places) + 1}\n0000000000 65535 f \n".encode()
        out += b"".join(f"{at:010} 00000 n \n".encode() for at in places)
        out += f"trailer << /Size {len(places) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(out)
        return path


def chapters(name: str, count: int, seed: int) -> list[tuple[str, list[str]]]:
    """A cover, then as many pages as asked for. Long manuals go round again with new advice."""
    rnd = random.Random(seed)
    facts = {"name": name, "hero": rnd.choice(HEROES), "place": rnd.choice(PLACES)}
    pages = [("", [])]
    while len(pages) < count:
        for heading, paragraphs in CHAPTERS:
            again = (len(pages) - 1) // len(CHAPTERS)
            title = f"{heading}, part {again + 1}" if again else heading
            pages.append((title, [p.format(**facts) for p in paragraphs]))
    return pages[:count]


def hills(seed: int, ink: str, x: float, y: float, wide: float, tall: float) -> str:
    """Moonlit hills, drawn with lines rather than dots, so they stay sharp however close they are."""
    rnd = random.Random(seed)
    draw = f"q {x} {y} {wide} {tall:.0f} re W n 0.10 0.07 0.22 rg {x} {y} {wide} {tall:.0f} re f 1 0.94 0.78 rg\n"
    for _ in range(40):
        draw += f"{x + rnd.uniform(0, wide):.1f} {y + tall * rnd.uniform(0.5, 1):.1f} 1.6 1.6 re f\n"
    moon, size = x + wide * rnd.uniform(0.2, 0.8), tall * 0.24
    draw += f"1 J {size:.0f} w 1 0.88 0.6 RG {moon:.0f} {y + tall * 0.7:.0f} m {moon:.0f} {y + tall * 0.7:.0f} l S\n"
    for shade in (0.55, 0.8, 1):
        top = y + tall * (0.62 - shade * 0.4)
        bends = [f"{x + wide * i / 6:.0f} {top + rnd.uniform(-0.12, 0.12) * tall:.0f}" for i in range(7)]
        red, green, blue = (float(part) * shade for part in ink.split())
        draw += (f"{red:.2f} {green:.2f} {blue:.2f} rg {x} {y} m {bends[0]} l {' '.join(bends[1:4])} c "
                 f"{' '.join(bends[4:7])} c {x + wide} {y} l f\n")
    return draw + "Q\n"


def _photo(pdf: Pdf, shot: pygame.Surface) -> int:
    data = io.BytesIO()
    pygame.image.save(shot, data, "page.jpg")
    return pdf.stream(data.getvalue(), f" /Type /XObject /Subtype /Image /Width {shot.get_width()} /Height "
                      f"{shot.get_height()} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode", packed=True)


def typeset(path: Path, name: str, count: int = 16, seed: int = 0, extra: str = "",
            page: tuple[int, int] = PAGE, scene: str = "") -> Path:
    pdf, (wide, tall) = Pdf(), page
    plain = pdf.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    bold = pdf.add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    cover = _photo(pdf, covers.paint(name, (wide * 2, tall * 2), scene))
    ink = " ".join(f"{c / 255:.2f}" for c in covers.palette(name)[1])
    words = f"/Font << /F {plain} 0 R /B {bold} 0 R >>"

    def say(text: str, font: str, size: float, x: float, y: float) -> str:
        text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        return f"BT /{font} {size} Tf {x:.1f} {y:.1f} Td ({text}) Tj ET\n"

    for number, (heading, paragraphs) in enumerate(chapters(name, count, seed)):
        if number == 0:                         # the title is there as words too, under the picture
            draw = say(name, "B", 20, 34, tall / 2) + f"q {wide} 0 0 {tall} 0 0 cm /I Do Q"
            pdf.page(page, pdf.stream(draw.encode("cp1252", "replace")), f"{words} /XObject << /I {cover} 0 R >>", extra)
            continue
        draw = f"{ink} rg 0 {tall - 52} {wide} 52 re f 1 1 1 rg\n" + say(heading, "B", 20, 34, tall - 34)
        draw += "0.12 0.10 0.16 rg\n"
        y = tall - 86.0
        for paragraph in paragraphs:
            for line in textwrap.wrap(paragraph, (wide - 68) * 58 // 328):
                draw += say(line, "F", 11.5, 34, y)
                y -= 16.5
            y -= 9
        if heading.startswith("Controls"):
            draw += (f"q 1 0 0 1 {(wide - 396) / 2:.0f} -40 cm 0.85 0.84 0.88 rg 60 130 276 110 re f {ink} rg "
                     "100 168 54 18 re f 118 150 18 54 re f 250 170 24 24 re f 284 188 24 24 re f "
                     "0.35 0.33 0.42 rg 178 158 18 8 re f 204 158 18 8 re f Q\n")
        elif y > 200 and heading != "Notes":
            draw += hills(seed + number, ink, 34, 60, wide - 68, y - 80)
        draw += "0.45 0.42 0.5 rg\n" + say(str(number + 1), "F", 10, 34 if number % 2 else wide - 46, 28)
        pdf.page(page, pdf.stream(draw.encode("cp1252", "replace")), words, extra)
    return pdf.save(path)


def _photograph(name: str, heading: str, paragraphs: list[str], number: int, seed: int, height: int,
                shape: tuple[int, int], scene: str) -> pygame.Surface:
    """One page, as a scanner would have seen it: cream, unevenly lit and not quite straight."""
    unit = height / shape[1]
    wide, tall = round(shape[0] * unit), height
    fonts = {size: pygame.font.Font(str(FONTS / f"DejaVuSans{'-Bold' if size > 14 else ''}.ttf"), round(size * unit))
             for size in (10, 13, 20)}
    page = pygame.Surface((wide, tall))

    def say(text: str, size: int, x: float, y: float, tone=(42, 36, 44)) -> None:
        page.blit(fonts[size].render(text, True, tone), (x * unit, y * unit))
    if number == 0:
        page.blit(covers.paint(name, (wide, tall), scene), (0, 0))
    else:
        page.fill((246, 239, 222))
        page.fill(covers.palette(name)[1], (0, 0, wide, round(46 * unit)))
        say(heading, 20, 28, 10, (255, 246, 226))
        y = 74
        for paragraph in paragraphs:
            for line in textwrap.wrap(paragraph, (shape[0] - 56) * 44 // 340):
                say(line, 13, 28, y)
                y += 21
            y += 11
        room = shape[1] - 52 - y
        if room > 120 and number % 3:           # something to look at
            area = round(28 * unit), round((y + 6) * unit), wide - round(56 * unit), round(room * unit)
            page.blit(covers.paint(name, area[2:], "", seed * 40 + number, False), area)
            pygame.draw.rect(page, (42, 36, 44), area, max(1, round(unit)))
        say(str(number + 1), 10, 28 if number % 2 else shape[0] - 46, shape[1] - 28)
    rnd = random.Random(seed * 100 + number)
    for _ in range(160 if number else 0):
        x, y, tone = rnd.randrange(wide), rnd.randrange(tall), rnd.randint(190, 226)
        page.fill((tone, tone - 10, tone - 34), (x, y, rnd.randint(1, 3), rnd.randint(1, 3)))
    if number == 0:
        return page
    tilted = pygame.transform.rotozoom(page, rnd.uniform(-0.5, 0.5), 1.01)
    scan = pygame.Surface((wide, tall))
    scan.fill((225, 216, 198))
    scan.blit(tilted, ((wide - tilted.get_width()) // 2, (tall - tilted.get_height()) // 2))
    return scan


def scanned(path: Path, name: str, count: int = 12, seed: int = 0, height: int = 1400, spreads: bool = False,
            page: tuple[int, int] = PAGE, scene: str = "", wrapped: bool = False) -> Path:
    """spreads puts two pages in one picture, which is how many manuals were scanned. wrapped does that
    to the covers alone: the booklet was opened flat, so the back is on the left and the front on the right."""
    pygame.font.init()
    pages = chapters(name, count, seed)
    shots = [_photograph(name, heading, text, number, seed, height, page, scene)
             for number, (heading, text) in enumerate(pages)]
    return _bound(path, shots, page[1], spreads, wrapped)


def rescanned(path: Path, source: Path, spreads: bool = False, wrapped: bool = False) -> Path:
    """The pages of a finished manual again, as somebody else might have scanned them. See scanned()."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["pdftoppm", "-r", "200", "-png", str(source), f"{folder}/page"], check=True)
        shots = [pygame.image.load(file) for file in sorted(Path(folder).glob("page*.png"))]
    return _bound(path, shots, 340, spreads, wrapped)


def _bound(path: Path, shots: list[pygame.Surface], tall: int, spreads: bool, wrapped: bool) -> Path:
    """tall is the height of a page in points."""
    pdf, height = Pdf(), shots[0].get_height()
    if spreads:
        pairs = [shots[:1]] + [shots[i:i + 2] for i in range(1, len(shots), 2)]
        shots = []
        for pair in pairs:
            wide = pygame.Surface((pair[0].get_width() * len(pair), height))
            for side, shot in enumerate(pair):
                wide.blit(shot, (side * shot.get_width(), 0))
            shots.append(wide)
    if wrapped:
        back, front = shots.pop(), shots[0]
        shots[0] = pygame.Surface((back.get_width() + front.get_width(), height))
        shots[0].blit(back, (0, 0))
        shots[0].blit(front, (back.get_width(), 0))
    for shot in shots:
        picture = _photo(pdf, shot)
        size = round(shot.get_width() * tall / height, 1), tall
        pdf.page(size, pdf.stream(f"q {size[0]} 0 0 {size[1]} 0 0 cm /I Do Q".encode()), f"/XObject << /I {picture} 0 R >>")
    return pdf.save(path)
