"""Virtual clock: an event queue that jumps from event to event, never waiting in real time."""
from __future__ import annotations

import heapq
from collections.abc import Callable
from typing import Any


class Timer:
    """Handle of a scheduled call; cancel() prevents it from running."""

    __slots__ = ("time", "cancelled", "_fn", "_args")

    def __init__(self, time: float, fn: Callable[..., Any], args: tuple) -> None:
        self.time = time
        self.cancelled = False
        self._fn = fn
        self._args = args

    def cancel(self) -> None:
        self.cancelled = True


class Simulator:
    """Times are in milliseconds. Events at the same time run in the order they were scheduled."""

    def __init__(self) -> None:
        self.now = 0.0
        self._queue: list[tuple[float, int, Timer]] = []
        self._count = 0

    def at(self, time: float, fn: Callable[..., Any], *args: Any) -> Timer:
        if not time >= self.now:  # also rejects NaN
            raise ValueError(f"cannot schedule at {time}, now is {self.now}")
        timer = Timer(time, fn, args)
        heapq.heappush(self._queue, (time, self._count, timer))
        self._count += 1
        return timer

    def after(self, delay: float, fn: Callable[..., Any], *args: Any) -> Timer:
        return self.at(self.now + delay, fn, *args)

    def run(self, until: float | None = None) -> None:
        """Run until the queue is empty, or up to and including time `until`."""
        while self._queue and (until is None or self._queue[0][0] <= until):
            time, _, timer = heapq.heappop(self._queue)
            if timer.cancelled:
                continue
            self.now = time
            timer._fn(*timer._args)
        if until is not None:
            self.now = max(self.now, until)
