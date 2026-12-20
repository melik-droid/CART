"""A lossy, slow link between two UDP agents.

Each direction is a Channel: every packet takes one frame, frames go one after another, and
a packet arrives half an RTT after its frame is sent, unless the loss model drops its slot.
"""
from __future__ import annotations

from ..sim.loss import LossModel


class Channel:
    """One direction of the link. Pure: the caller gives the time."""

    def __init__(self, loss: LossModel, rtt_ms: float, frame_ms: float) -> None:
        self.loss = loss
        self.rtt_ms = rtt_ms
        self.frame_ms = frame_ms
        self.slots = 0
        self._free_at = 0.0  # when the transmitter is free again

    def admit(self, now: float) -> float | None:
        """Delivery time of a packet handed over at `now`, or None if it is lost.

        A lost packet still uses its frame, as on a real link."""
        sent = max(now, self._free_at) + self.frame_ms
        self._free_at = sent
        slot = self.slots
        self.slots += 1
        if self.loss.lost(slot):
            return None
        return sent + self.rtt_ms / 2
