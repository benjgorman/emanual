# Copyright (c) 2026 Benjamin Gorman and eManuAL contributors
# SPDX-License-Identifier: GPL-3.0-only (additional terms: see NOTICE. AL and his artwork are licensed separately)
import threading
import time

from emanual.loader import Loader


def wait(loader):
    limit = time.monotonic() + 5
    while not loader.idle:
        assert time.monotonic() < limit
        time.sleep(0.001)


def test_the_most_important_is_made_first_and_only_once():
    made = []
    loader = Loader(lambda key, job: (made.append(key) or key * 2, 1), 100)
    loader.want([3, 1, 2])
    wait(loader)
    loader.want([1, 2, 3])
    wait(loader)
    assert made == [3, 1, 2] and loader.get(3) == 6 and loader.get(9) is None and loader.changes == 3
    loader.close()


def test_the_budget_is_kept_and_wanted_things_are_never_dropped():
    loader = Loader(lambda key, job: (key, 10), 30)
    for start in range(20):
        loader.want(range(start, start + 2))
        wait(loader)
        assert len(loader.keys()) <= 3 and {start, start + 1} <= set(loader.keys())
    loader.want(range(6))                       # more than the budget allows, but all on screen
    wait(loader)
    assert set(loader.keys()) == set(range(6))
    loader.close()


def test_work_nobody_wants_any_more_is_stopped():
    started, stopped = threading.Event(), threading.Event()

    def make(key, job):
        if key == "slow":
            job.on_cancel(stopped.set)
            started.set()
            assert stopped.wait(5)
        return key, 1
    loader = Loader(make, 10)
    loader.want(["slow"])
    assert started.wait(5)
    loader.want(["quick"])
    wait(loader)
    assert stopped.is_set() and loader.keys() == ["quick"] and not loader.ready("slow")
    loader.close()


def test_a_failure_is_remembered_and_does_no_other_harm(capsys):
    def make(key, job):
        if key == "bad":
            raise ValueError("on purpose")
        return key, 1
    loader = Loader(make, 10)
    loader.want(["bad", "good"])
    wait(loader)
    assert loader.ready("bad") and loader.get("bad") is None and loader.keys() == ["good"]
    loader.close()


def test_closing_stops_the_threads():
    loader = Loader(lambda key, job: (key, 1), 10, threads=2)
    loader.close()
    for thread in loader._threads:
        thread.join(2)
        assert not thread.is_alive()
