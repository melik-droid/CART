"""One-way link: frames, transmission time, propagation delay and loss."""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from .clock import Simulator
from .loss import LossModel


@dataclass(frozen=True)
class LinkConfig:
    """
    frame_bytes:  most bytes one frame carries; larger packets are split into several frames
    rtt_ms:       round-trip propagation delay, without transmission time
    rate_bps:     data rate while transmitting
    fixed_frames: True:  every frame takes the time of a full one, however little it carries,
                         and frames start on slot boundaries (satellite IoT)
                  False: transmission time follows the bytes sent (general wireless)
    """

    frame_bytes: int
    rtt_ms: float
    rate_bps: float
    fixed_frames: bool = True

    def __post_init__(self) -> None:
        if self.frame_bytes < 1 or self.rtt_ms < 0 or self.rate_bps <= 0:
            raise ValueError(f"invalid link: {self}")

    @property
    def frame_ms(self) -> float:
        """Transmission time of a full frame."""
        return self.frame_bytes * 8000 / self.rate_bps


@dataclass
class LinkStats:
    packets: int = 0
    packets_lost: int = 0
    frames: int = 0
    frames_lost: int = 0
    bytes: int = 0  # packet bytes, without the unused part of fixed frames
    airtime_ms: float = 0.0


class Link:
    """Sends packets in order, one frame at a time. Use one Link per direction.

    A packet arrives when its last frame does; if any of its frames is lost, it never arrives.
    Lost frames still take transmission time. With fixed frames the loss model is asked about
    the time slot, so the channel goes on changing while nothing is sent; otherwise about the
    number of frames sent so far.
    """

    def __init__(
        self, sim: Simulator, config: LinkConfig, loss: LossModel, deliver: Callable[[bytes], None]
    ) -> None:
        self.sim = sim
        self.config = config
        self.loss = loss
        self.deliver = deliver
        self.stats = LinkStats()
        self._next_slot = 0  # fixed frames: first free slot
        self._free_at = 0.0  # otherwise: when the link becomes idle

    def send(self, data: bytes) -> float:
        """Queue one packet. Returns the time its last frame leaves the sender."""
        if not data:
            raise ValueError("empty packet")
        c, s = self.config, self.stats
        count = math.ceil(len(data) / c.frame_bytes)
        if c.fixed_frames:
            # the small tolerance keeps a float error from skipping a slot
            first = max(self._next_slot, math.ceil(self.sim.now / c.frame_ms - 1e-9))
            self._next_slot = first + count
            done = self._next_slot * c.frame_ms
            airtime = count * c.frame_ms
        else:
            first = s.frames
            airtime = len(data) * 8000 / c.rate_bps
            done = self._free_at = max(self._free_at, self.sim.now) + airtime

        lost = sum(self.loss.lost(i) for i in range(first, first + count))
        s.packets += 1
        s.packets_lost += lost > 0
        s.frames += count
        s.frames_lost += lost
        s.bytes += len(data)
        s.airtime_ms += airtime
        if not lost:
            self.sim.at(done + c.rtt_ms / 2, self.deliver, data)
        return done
