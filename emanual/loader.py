# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
"""Makes slow things on background threads: the most wanted first, and only the recent ones kept.

The interface says what it wants whenever that changes. Anything no longer wanted is stopped, and
once the budget is spent the results nobody has looked at for longest are dropped. This is what
keeps a 200-page manual from ever being in memory at once.
"""

from __future__ import annotations

import threading
import traceback
from collections import OrderedDict
from collections.abc import Callable, Hashable, Iterable
from typing import Any


class Job:
    """One piece of work in progress. Whoever does it can say how to stop it early."""

    def __init__(self) -> None:
        self.cancelled = False
        self._stop: Callable[[], None] | None = None

    def on_cancel(self, stop: Callable[[], None]) -> None:
        self._stop = stop
        if self.cancelled:
            stop()

    def cancel(self) -> None:
        self.cancelled = True
        if self._stop:
            self._stop()


class Loader:
    def __init__(self, make: Callable[[Any, Job], tuple[Any, int]], budget: int, threads: int = 1):
        """make(key, job) returns (result, cost). A result of None means it could not be made."""
        self._make = make
        self._budget = budget
        self._lock = threading.Condition()
        self._wanted: list[Hashable] = []
        self._jobs: dict[Hashable, Job] = {}
        self._made: OrderedDict[Hashable, tuple[Any, int]] = OrderedDict()
        self._closed = False
        self.changes = 0                        # goes up whenever something new is ready
        self._threads = [threading.Thread(target=self._work, daemon=True) for _ in range(threads)]
        for thread in self._threads:
            thread.start()

    # For the interface: none of these ever wait for work to finish ---------------------------------

    def want(self, keys: Iterable[Hashable]) -> None:
        """Everything that is wanted now, most important first. Replaces the previous list."""
        with self._lock:
            keys = list(dict.fromkeys(keys))
            if keys == self._wanted:
                return
            self._wanted = keys
            stale = [job for key, job in self._jobs.items() if key not in keys]
            self._lock.notify_all()
        for job in stale:
            job.cancel()

    def get(self, key: Hashable) -> Any:
        with self._lock:
            if key not in self._made:
                return None
            self._made.move_to_end(key)
            return self._made[key][0]

    def ready(self, key: Hashable) -> bool:
        """True once it has been made, or has turned out to be impossible."""
        with self._lock:
            return key in self._made

    def keys(self) -> list[Hashable]:
        with self._lock:
            return [key for key, (result, _) in self._made.items() if result is not None]

    @property
    def idle(self) -> bool:
        with self._lock:
            return not self._jobs and self._next() is None

    def close(self) -> None:
        with self._lock:
            self._closed, self._wanted = True, []
            jobs = list(self._jobs.values())
            self._made.clear()
            self._lock.notify_all()
        for job in jobs:
            job.cancel()

    # On the background threads ----------------------------------------------------------------------

    def _next(self) -> Hashable | None:
        return next((k for k in self._wanted if k not in self._made and k not in self._jobs), None)

    def _work(self) -> None:
        while True:
            with self._lock:
                while not self._closed and (key := self._next()) is None:
                    self._lock.wait()
                if self._closed:
                    return
                job = self._jobs[key] = Job()
            try:
                result, cost = self._make(key, job)
            except Exception:
                traceback.print_exc()
                result, cost = None, 0
            with self._lock:
                del self._jobs[key]
                if not job.cancelled and not self._closed:
                    self._made[key] = result, cost
                    self._tidy()
                    self.changes += 1
                self._lock.notify_all()

    def _tidy(self) -> None:
        """Drop the least recently used, but never anything that is wanted now."""
        spent = sum(cost for _, cost in self._made.values())
        for key in list(self._made):
            if spent <= self._budget:
                break
            if key not in self._wanted:
                spent -= self._made.pop(key)[1]
