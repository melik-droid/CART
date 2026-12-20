"""What the protocol core asks its driver to do, and the times it counts with.

The core does no I/O and never reads a clock. The driver (simulator or UDP) calls it with
the current time in milliseconds when something happens, carries out the actions it returns,
and calls on_timer at next_timeout().
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Timing:
    """What an endpoint assumes about the link. Wrong values cost time or frames, not correctness."""

    rtt_ms: float = 600.0
    frame_ms: float = 85 * 8000 / 26_000  # transmission time of one full frame
    frame_bytes: int = 85
    reorder_ms: float = 10.0  # how long a missing packet may be late before it counts as lost
    recover_ms: float = 200.0  # the sender's allowance for recovery before it expects an answer
    max_requests: int = 10  # the receiver gives up after asking this often for one packet
    max_probes: int = 6  # the sender gives up after this many probes without an answer

    @property
    def answer_ms(self) -> float:
        """Longest time from sending a control packet to receiving the first frame it causes.

        Up to one frame to wait for a slot and one to transmit, in each direction.
        """
        return self.rtt_ms + 4 * self.frame_ms


@dataclass
class ReceiveStats:
    """What it took to receive one message."""

    requests: int = 0  # times a NACK was sent
    requested_packets: int = 0
    recover_calls: int = 0
    recover_ms: float = 0.0
    blocks_tried: int = 0
    blocks_recovered: int = 0
    hash_failures: int = 0  # complete, but not the message that was sent


@dataclass
class SendStats:
    """What it took to send one message."""

    packets: int = 0  # all data packets, with the next two
    resent_packets: int = 0  # because of a NACK
    probes: int = 0
    first_probe_at: float = float("inf")
    bytes: int = 0


@dataclass(frozen=True)
class Send:
    """Put one packet on the link."""

    data: bytes


@dataclass(frozen=True)
class Recover:
    """Call Recoverer.recover, then pass its result to on_recovered once it is ready.

    With CART + FEC (cart.baselines.hybrid) there are no digests but `equations`: then call
    ParityRecoverer.solve(equations, history) instead. The results are passed on the same way.
    """

    message_no: int
    tokens: list[int | None]
    missing: dict[int, list[int]]
    digests: dict[int, bytes]
    history: list[str] = field(default_factory=list)
    equations: Any = None


@dataclass(frozen=True)
class Deliver:
    """A message arrived, and matches the sender's hash."""

    message_no: int
    tokens: list[int]
    stats: ReceiveStats
    text: str = ""


@dataclass(frozen=True)
class Acked:
    """The other side has the message."""

    message_no: int
    stats: SendStats


@dataclass(frozen=True)
class Failed:
    """Gave up on a message. `sending` tells which side of it we were."""

    message_no: int
    sending: bool
    stats: SendStats | ReceiveStats


Action = Send | Recover | Deliver | Acked | Failed
