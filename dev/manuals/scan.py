# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Prints a manual, then scans it badly: black and white inside, a little crooked, with a shadow at the fold and no words in
the file. A rough one was read a hundred times first, then scanned in a hurry with the lid up."""
import math, random, subprocess
import pygame
from kit import WORK, jpeg
from makepdf import Pdf
SIZE, POINTS = 1240, 340.16
def plain(tone, size=(SIZE, SIZE)):
    s = pygame.Surface(size); s.fill(tone); return s
def shade(out, mask, x=0, y=0):
    """Darkens out by a picture in which white changes nothing."""
    out.blit(mask, (x, y), special_flags=pygame.BLEND_RGB_MULT)
def grain(rnd, strength):
    small, noise = pygame.Surface((310, 310)), pygame.Surface((SIZE, SIZE))
    for y in range(310):
        for x in range(310): v = rnd.randrange(strength); small.set_at((x, y), (v, v, v))
    for y in range(0, SIZE, 310):
        for x in range(0, SIZE, 310): noise.blit(pygame.transform.rotate(small, rnd.choice((0, 90, 180, 270))), (x, y))
    return noise
def blotches(rnd, low, cells=7):
    """Uneven light, or damp: a handful of greys, stretched until they are soft."""
    small = pygame.Surface((cells, cells))
    for y in range(cells):
        for x in range(cells): v = rnd.randint(low, 255); small.set_at((x, y), (v, v, v))
    return pygame.transform.smoothscale(small, (SIZE, SIZE))
def handled(page, rnd, left):
    """A pocket, a thumb and two staples. left is whether the fold is on that side."""
    outer, inward = (SIZE - 1, -1) if left else (0, 1)
    if rnd.random() < .7:                       # a crease across an outer corner: pale where the ink has cracked, with a shadow
        far, down, low = rnd.randint(130, 330), rnd.randint(130, 380), rnd.random() < .6
        a, b = (outer + inward * far, SIZE if low else 0), (outer, SIZE - down if low else down)
        points = [(a[0] + (b[0] - a[0]) * i / 26 + rnd.uniform(-2, 2), a[1] + (b[1] - a[1]) * i / 26 + rnd.uniform(-2, 2)) for i in range(27)]
        pygame.draw.lines(page, (128, 126, 120), False, [(x + 2, y + 2) for x, y in points], 2); pygame.draw.lines(page, (246, 244, 238), False, points, 2)
        for x, y in points:
            if rnd.random() < .5: pygame.draw.circle(page, (244, 242, 236), (x, y), rnd.randint(1, 4))
    x, y, small = outer + inward * 30, rnd.randint(420, SIZE - 260), pygame.Surface((30, 30))          # where the page is turned
    for i in range(30):
        for j in range(30): v = 255 - int(52 * max(0, 1 - math.hypot(i - 14.5, j - 14.5) / 14) ** 1.5); small.set_at((i, j), (v, v, v))
    shade(page, pygame.transform.smoothscale(small, (320, 420)), x - 160, y - 210)
    for y in (300, SIZE - 330):                 # staples, seen from the inside
        x = 12 if left else SIZE - 16; pygame.draw.rect(page, (60, 58, 56), (x + 2, y + 2, 6, 76)); pygame.draw.rect(page, (204, 204, 200), (x, y, 5, 74))
def worn(page, rnd):
    """The cover has gone white along its edges."""
    for _ in range(230):
        side, along, deep = rnd.randrange(4), rnd.randrange(SIZE), int(abs(rnd.gauss(0, 3)))
        pygame.draw.circle(page, (226, 222, 214), ((along, deep), (along, SIZE - 1 - deep), (deep, along), (SIZE - 1 - deep, along))[side], rnd.randint(1, 3))
def dust(out, rnd, much):
    for _ in range(much):
        tone = rnd.choice((70, 110, 140, 160, 238)); pygame.draw.circle(out, (tone, tone, tone - 4), (rnd.randrange(SIZE), rnd.randrange(SIZE)), rnd.choice((1, 1, 1, 1, 1, 2)))
    for _ in range(much // 50):                 # hairs on the glass
        x, y, turn = rnd.randrange(SIZE), rnd.randrange(SIZE), rnd.uniform(0, 6.3); hair = []
        for _ in range(rnd.randint(14, 34)): hair.append((x, y)); turn += rnd.uniform(-.3, .3); x += 5 * math.cos(turn); y += 5 * math.sin(turn)
        pygame.draw.aalines(out, (120, 118, 114), False, hair)
def scan(printed, path, seed, rough=False):
    rnd = random.Random(seed)
    for old in WORK.glob("scan-*.png"): old.unlink()
    subprocess.run(["pdftoppm", "-r", "264", "-png", printed, WORK / "scan"], check=True)
    noise = grain(rnd, 22 if rough else 14); pdf = Pdf(); files = sorted(WORK.glob("scan-*.png"))
    for n, f in enumerate(files):
        page = pygame.image.load(f); colour, left = n in (0, len(files) - 1), n % 2 == 0
        if not colour: page = pygame.transform.grayscale(page)
        if rough:
            page = pygame.transform.smoothscale(page, (SIZE, SIZE))
            worn(page, rnd) if colour else handled(page, rnd, left)
            soft = SIZE * 7 // 10; page = pygame.transform.smoothscale(pygame.transform.smoothscale(page, (soft, soft)), (SIZE, SIZE))        # not quite in focus
        turn, loose = (rnd.choice((-1, 1)) * rnd.uniform(.5, 1.5), 8) if rough else (rnd.uniform(-.55, .55), 3)
        page = pygame.transform.rotozoom(page, turn, (.99 if rough else 1.012) * SIZE / page.get_width())
        out = plain((58, 56, 54) if rough else (24, 22, 22) if colour else (236, 234, 228))
        if rough: page.set_colorkey((0, 0, 0))  # what turning it left in the corners
        out.blit(page, page.get_rect(center=(SIZE // 2 + rnd.randint(-loose, loose), SIZE // 2 + rnd.randint(-loose, loose))))
        out.blit(plain((12, 11, 10) if colour else (40, 38, 35) if rough else (22, 20, 16)), (0, 0), special_flags=pygame.BLEND_RGB_MAX)      # ink is never quite black
        shade(out, plain((250, 245, 232) if rough else (248, 245, 236)))
        if rough: shade(out, blotches(rnd, 246 if colour else 226))
        if not colour:
            wide, dark = (170, 150) if rough else (90, 95); fold = pygame.Surface((wide, 1))
            for x in range(wide): v = 255 - int(dark * (1 - x / wide) ** 2.2); fold.set_at((x, 0), (v, v, v))
            fold = pygame.transform.scale(fold, (wide, SIZE)); shade(out, fold if left else pygame.transform.flip(fold, True, False), 0 if left else SIZE - wide)
        if rough:
            dust(out, rnd, 40 if colour else 110)
            for _ in range(0 if colour else 2): shade(out, plain((228, 228, 228), (rnd.randint(1, 2), SIZE)), rnd.randrange(SIZE))      # dirt under the lamp draws a line
        out.blit(noise, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        pygame.image.save(out, WORK / "scanned.png"); jpeg("scanned", 56 if rough and not colour else 70 if colour else 60)
        jpg = (WORK / "scanned.jpg").read_bytes()
        image = pdf.stream(jpg, f" /Type /XObject /Subtype /Image /Width {SIZE} /Height {SIZE} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode", packed=True)
        pdf.page((POINTS, POINTS), pdf.stream(f"q {POINTS} 0 0 {POINTS} 0 0 cm /I Do Q".encode()), f"/XObject << /I {image} 0 R >>")
    pdf.save(path)
