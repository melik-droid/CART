"""Frame loss models. Each answers one question: is the frame in slot i lost?

The answer for a slot is fixed by the seed (or the trace), whoever asks and in whatever
order. Methods compared with the same seed therefore face the same channel.
"""
from __future__ import annotations

import random
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol


class LossModel(Protocol):
    def lost(self, slot: int) -> bool: ...


class NoLoss:
    def lost(self, slot: int) -> bool:
        return False


class GilbertElliott:
    """Bursty loss: every frame in the bad state is lost, every frame in the good state arrives.

    rate:       long-run fraction of lost frames
    mean_burst: average number of consecutive lost frames
    """

    def __init__(self, rate: float, mean_burst: float, seed: int) -> None:
        if not 0 <= rate < 1 or mean_burst < 1:
            raise ValueError("need 0 <= rate < 1 and mean_burst >= 1")
        self._leave_bad = 1 / mean_burst
        self._enter_bad = rate / (1 - rate) / mean_burst
        if self._enter_bad > 1:
            raise ValueError(f"loss rate {rate} is not reachable with mean burst {mean_burst}")
        self._rng = random.Random(seed)
        self._slots = [self._rng.random() < rate]  # start in the long-run distribution

    def lost(self, slot: int) -> bool:
        if slot < 0:
            raise IndexError(slot)
        while len(self._slots) <= slot:
            change = self._leave_bad if self._slots[-1] else self._enter_bad
            self._slots.append(self._slots[-1] ^ (self._rng.random() < change))
        return self._slots[slot]


class IndependentLoss(GilbertElliott):
    """Every frame is lost with the same probability, regardless of the others."""

    def __init__(self, rate: float, seed: int) -> None:
        # With this burst length the next state does not depend on the current one.
        super().__init__(rate, 1 / (1 - rate) if rate < 1 else 1, seed)


class TraceLoss:
    """Replays a recorded list (from Sionna, A6). 1 = lost, 0 = arrived, one entry per slot.

    start: first entry to use, so that repeated runs can see different parts of the trace.
    The trace starts over when it ends; it should be longer than a run.
    """

    def __init__(self, trace: Iterable[int], start: int = 0) -> None:
        self._trace = [bool(x) for x in trace]
        self._start = start
        if not self._trace:
            raise ValueError("empty trace")

    @classmethod
    def from_file(cls, path: str | Path, start: int = 0) -> TraceLoss:
        """Text file of 0s and 1s; whitespace and lines starting with # are ignored."""
        lines = Path(path).read_text().splitlines()
        digits = "".join("".join(x.split()) for x in lines if not x.startswith("#"))
        if set(digits) - {"0", "1"}:
            raise ValueError(f"{path}: expected only 0 and 1")
        return cls(map(int, digits), start)

    @property
    def rate(self) -> float:
        return sum(self._trace) / len(self._trace)

    def lost(self, slot: int) -> bool:
        if slot < 0:
            raise IndexError(slot)
        return self._trace[(self._start + slot) % len(self._trace)]
