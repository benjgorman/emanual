# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Looks for manuals on a background thread so the interface never waits for the card."""

from __future__ import annotations

import threading
import traceback

from . import library, systems
from .platforms import Platform
from .prefs import Prefs


class Worker:
    """One look at the card. The interface polls these attributes and only sets progress.cancelled."""

    def __init__(self, platform: Platform, prefs: Prefs, root: str | None = None):
        self.platform = platform
        self.prefs = prefs
        self.root = root or platform.root
        self.progress = library.Progress()
        self.library: library.Library | None = None
        self.error = ""
        self.done = False
        self._thread = threading.Thread(target=self._guard, daemon=True)

    def start(self) -> Worker:
        self._thread.start()
        return self

    def cancel(self) -> None:
        self.progress.cancelled = True

    def _guard(self) -> None:
        try:
            self.run()
        except library.Cancelled:
            pass
        except OSError as error:
            self.error = error.strerror or str(error)
        except Exception:
            traceback.print_exc()
            self.error = "Something went wrong while looking for manuals"
        self.done = True

    def run(self) -> Worker:
        names = systems.load(self.platform.es_systems)
        found = library.scan(self.platform, names, self.root, self.progress)
        manuals = [(game.key, game.stamp) for shelf in found.shelves for game in shelf.games if game.manual]
        if manuals:                             # and not just a card that has been taken out
            self.prefs.tidy_covers(manuals)
        self.library = found
        return self
