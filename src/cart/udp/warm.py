"""Keeps the model's GPU awake between two messages of the demo.

A GPU that has been idle for a few seconds (measured on an M3) takes about 300 ms for the first
call instead of 130 ms. In a presentation there is always such a pause, so a dummy input runs
while nothing happens. It never changes a prediction, and it stops while a message is on its way.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Callable

EVERY_S = 0.3
LENGTH = 128  # shorter inputs did not keep the M3 awake


class WarmScorer:
    """A cart.recovery.lm.Scorer that also runs dummy inputs, never at the same time as a real one."""

    def __init__(self, scorer, is_idle: Callable[[], bool] = lambda: True) -> None:
        self._scorer = scorer
        self.is_idle = is_idle
        self._lock = threading.Lock()
        self._stop = threading.Event()
        sp = scorer.specials
        self._dummy = [sp.cls] + [sp.mask] * (LENGTH - 2) + [sp.sep]

    def __getattr__(self, name):  # name, specials, max_len, machine
        return getattr(self._scorer, name)

    def score(self, input_ids, mask_indices, top_k):
        with self._lock:
            return self._scorer.score(input_ids, mask_indices, top_k)

    def ping(self) -> bool:
        if not self.is_idle():
            return False
        with self._lock:
            self._scorer.score(self._dummy, [1], 1)
        return True

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        with self._lock:  # let a running dummy finish
            pass

    def _run(self) -> None:
        while not self._stop.wait(EVERY_S):
            self.ping()


class Activity:
    """Idle: nothing was sent or received for a while."""

    def __init__(self, quiet_ms: float, clock: Callable[[], float] = lambda: time.monotonic() * 1000) -> None:
        self.quiet_ms, self.clock = quiet_ms, clock
        self.last = clock() - quiet_ms

    def touch(self) -> None:
        self.last = self.clock()

    def idle(self) -> bool:
        return self.clock() - self.last >= self.quiet_ms
