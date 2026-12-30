# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""The window, and what is in it while the rest of eManuAL is still on its way.

This only needs the drawing and the settings, so there is something to look at as early as possible."""

from __future__ import annotations

import importlib
import threading

import pygame

from .platforms import Platform
from .prefs import Prefs
from .ui import DIM, HEIGHT, SMALL, WIDTH, Canvas, spin

BLINK = 45                                      # milliseconds between pictures while loading


def start(platform: Platform, size: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
    """Open the window, unless there is one already. A handheld always uses its whole screen, so size is only
    for a computer."""
    if pygame.display.get_surface():
        return
    # Only what is needed: starting the audio device would cost time and power.
    pygame.display.init()
    pygame.font.init()
    pygame.joystick.init()
    if platform.fullscreen:
        # The same call as the Pygame title KNULLI ships; its display driver has one mode.
        info = pygame.display.Info()
        pygame.display.set_mode((info.current_w, info.current_h))
        pygame.mouse.set_visible(False)
    else:
        pygame.display.set_mode(size, pygame.RESIZABLE)
    pygame.display.set_caption("eManuAL")


def show(canvas: Canvas, screen: pygame.Surface) -> None:
    """Put the canvas on the display, the right way up for however the handheld is held."""
    image = canvas.surface
    if canvas.turned:                           # its own left or right side is the lower one now
        image = pygame.transform.rotate(image, -90 if canvas.turned == "left" else 90)
    if image.get_size() != screen.get_size():   # only on a screen smaller than any we lay things out for
        image = pygame.transform.smoothscale(image, screen.get_size())
    screen.blit(image, (0, 0))
    pygame.display.flip()


def opening(canvas: Canvas, step: int, note: str = "") -> None:
    """AL has found something to read while we wait."""
    canvas.backdrop()
    canvas.standing("read", "", 252)
    middle, down = canvas.wide // 2, canvas.drop
    canvas.name(middle, down + 296, centre=True)
    canvas.spinner(middle, down + 362, step, 2)
    canvas.text("Opening the collection", middle, down + 420, SMALL, DIM, centre=True)
    if note:
        canvas.text(canvas.fit(note, 400, SMALL), middle, down + 444, SMALL, DIM, centre=True)


def load(platform: Platform) -> Canvas:
    """Open the window, and keep the spinner turning until everything else has been loaded. Returns what it
    has drawn on, which is quicker than starting again with a new one."""
    start(platform)
    canvas, prefs = Canvas(platform.fallback_fonts), Prefs(platform.home)
    canvas.present = prefs.present
    canvas.resize(*pygame.display.get_surface().get_size())
    # Whatever goes wrong here goes wrong again, and is reported, when it is imported for real.
    rest = threading.Thread(target=importlib.import_module, args=(f"{__package__}.app",), daemon=True)
    rest.start()
    while rest.is_alive():
        opening(canvas, spin(pygame.time.get_ticks(), prefs.calm))
        if canvas.cast:
            _, x, y, scale = canvas.cast
            picture, _, lift = canvas.art.moves["read"][0]
            canvas.surface.blit(canvas.art.picture("al", picture, scale), (x, y - lift * scale))
        show(canvas, pygame.display.get_surface())
        pygame.time.wait(BLINK)                 # Pygame's clock only starts with the first wait
    return canvas
