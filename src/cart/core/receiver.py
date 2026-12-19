"""Receiver: finds gaps, fills them by recovery or retransmission, delivers verified messages.

A missing packet is first *pending*: it may still arrive. When its time has passed it is
*lost*, and the gap policy says what to do. A packet that is asked for is pending again, so a
lost NACK and a lost retransmission are handled like any other loss.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum, auto

from ..interface import Result
from .events import Action, Deliver, Failed, ReceiveStats, Recover, Send, Timing
from .packet import ControlPacket, DataPacket, PacketType, encode_control
from .packetizer import PacketConfig, Reassembly

CONTROL_HEADER_BYTES = 3
MAX_HASH_FAILURES = 3  # wrong recovery, then everything sent again, then give up
REMEMBERED = 4096  # finished messages we can still acknowledge again
_EPS = 1e-6


class Step(Enum):
    WAIT = auto()  # something may still arrive
    RECOVER = auto()  # try the language model on the lost packets
    REQUEST = auto()  # send a NACK for the lost packets


@dataclass(frozen=True)
class Gap:
    """What a gap policy can base its decision on."""

    lost: list[int]
    pending: list[int]
    requested: bool  # a pending packet was asked for, so the message waits a round trip anyway
    recoverable: bool  # recovery alone could replace all lost packets
    tried: bool  # recovery already failed with everything that is here


GapPolicy = Callable[[Gap], Step]


def recover_first(gap: Gap) -> Step:
    """CART: recovery first, NACK if it cannot work or did not work.

    If one lost packet has to be requested, all are: the round trip is spent either way.
    The adaptive flow (docs/KARARLAR.md, section 3) would replace this function.
    """
    if not gap.lost:
        return Step.WAIT
    if gap.requested or gap.tried or not gap.recoverable:
        return Step.REQUEST
    return Step.WAIT if gap.pending else Step.RECOVER


def request_only(gap: Gap) -> Step:
    """No recovery: ask for every lost packet at once."""
    return Step.REQUEST if gap.lost else Step.WAIT


@dataclass
class _Incoming:
    parts: Reassembly
    due: dict[int, float]  # packet number -> when it counts as lost
    wake: float | None = None  # when the next pending packet counts as lost
    last_arrival: float = 0.0  # when the last packet sent or requested so far should be here
    newest: int = -1  # highest packet number received
    requested: set[int] = field(default_factory=set)
    requested_at: float = float("-inf")
    asked: Counter[int] = field(default_factory=Counter)  # packet number -> times requested
    recovering: bool = False
    tried_with: int = -1  # packets received when recovery last failed
    trusted: bool = True  # False after a wrong recovery: only retransmission from then on
    stats: ReceiveStats = field(default_factory=ReceiveStats)


class Receiver:
    def __init__(
        self,
        config: PacketConfig = PacketConfig(),
        timing: Timing = Timing(),
        policy: GapPolicy = recover_first,
    ) -> None:
        self.config = config
        self.timing = timing
        self.policy = policy
        self._in: dict[int, _Incoming] = {}
        self._finished: dict[int, bool] = {}  # message number -> delivered

    def on_data(self, packet: DataPacket, now: float) -> list[Action]:
        """Raises ValueError, and changes nothing, if the packet does not fit its message."""
        no, n = packet.header.message_no, packet.header.packet_no
        if no in self._finished:
            return [self._ack(no)] if packet.wants_answer and self._finished[no] else []
        message = self._in.get(no)
        if message is None:
            parts = Reassembly(packet, self.config)
            message = self._in[no] = _Incoming(parts, dict.fromkeys(range(parts.packet_count), now))
        else:
            message.parts.add(packet)
        message.requested.discard(n)
        if packet.wants_answer:
            self._probed(message, now)
        elif n > message.newest:
            self._reschedule(message, n, now)
        message.newest = max(message.newest, n)
        return self._progress(no, message, now)

    def on_recovered(self, message_no: int, results: dict[int, Result], now: float) -> list[Action]:
        message = self._in.get(message_no)
        if message is None or not message.recovering:
            return []  # the missing packets came in the meantime
        message.recovering = False
        s = message.stats
        s.recover_ms += max((r.elapsed_ms for r in results.values()), default=0.0)
        still_missing = message.parts.recover_input()[1]
        for block, result in results.items():
            if result.tokens is not None and block in still_missing:
                s.blocks_recovered += message.parts.fill(block, result.tokens)
        return self._progress(message_no, message, now)

    def next_timeout(self) -> float | None:
        return min((m.wake for m in self._in.values() if m.wake is not None), default=None)

    def on_timer(self, now: float) -> list[Action]:
        actions: list[Action] = []
        for no, message in list(self._in.items()):
            if message.wake is not None and message.wake <= now + _EPS:
                actions += self._progress(no, message, now)
        return actions

    def _reschedule(self, message: _Incoming, n: int, now: float) -> None:
        """Packet n of the first transmission is here: later ones follow frame by frame."""
        t, parts = self.timing, message.parts
        sent = parts.packet_count + (self.config.exact_copies - 1) * parts.exact_packets
        message.last_arrival = now + (sent - 1 - n) * t.frame_ms
        for i in range(parts.packet_count):
            if i in message.requested:
                continue
            last = i  # place of the packet's last copy in the sending order
            if i < parts.exact_packets and self.config.exact_copies > 1:
                last += parts.packet_count + (self.config.exact_copies - 2) * parts.exact_packets
            if last > n:
                message.due[i] = now + (last - n) * t.frame_ms + t.reorder_ms
            elif message.newest < i:
                message.due[i] = now + t.reorder_ms

    def _probed(self, message: _Incoming, now: float) -> None:
        """The sender has stopped sending and heard nothing, so nothing more is on the way.

        Except what we asked for so recently that the NACK and the probe crossed.
        """
        if now >= message.requested_at + self.timing.answer_ms:
            message.requested.clear()
        for n in message.due.keys() - message.requested:
            message.due[n] = min(message.due[n], now)

    def _progress(self, no: int, message: _Incoming, now: float) -> list[Action]:
        """Finish the message, or let the policy take the next step."""
        missing = message.parts.missing_packets()
        if not missing:
            if message.parts.verified():
                self._finish(no, True)
                tokens = message.parts.tokens()
                assert tokens is not None
                return [Deliver(no, tokens, message.stats), self._ack(no)]
            missing = self._start_over(message, now)
            if message.stats.hash_failures >= MAX_HASH_FAILURES:
                self._finish(no, False)
                return [Failed(no, False, message.stats)]
        if message.recovering:
            message.wake = None  # on_recovered comes next
            return []

        lost = [n for n in missing if message.due[n] <= now + _EPS]
        pending = [n for n in missing if message.due[n] > now + _EPS]
        gap = Gap(
            lost,
            pending,
            requested=any(n in message.requested for n in pending),
            recoverable=message.trusted and message.parts.recoverable(lost),
            tried=message.tried_with == message.parts.received,
        )
        message.wake = min((message.due[n] for n in pending), default=None)
        step = self.policy(gap)
        if step == Step.RECOVER:
            message.wake = None
            return [self._recover(no, message)]
        if step == Step.REQUEST:
            return self._request(no, message, lost, now)
        return []

    def _start_over(self, message: _Incoming, now: float) -> list[int]:
        """All there, but the hash is wrong: ask again for what was recovered, or for everything."""
        message.stats.hash_failures += 1
        message.trusted = False
        message.recovering = False
        if not message.parts.drop_recovered():
            message.parts.clear()
        missing = message.parts.missing_packets()
        message.due.update(dict.fromkeys(missing, now))
        return missing

    def _recover(self, no: int, message: _Incoming) -> Recover:
        tokens, missing, digests = message.parts.recover_input()
        message.recovering = True
        message.tried_with = message.parts.received
        message.stats.recover_calls += 1
        message.stats.blocks_tried += len(missing)
        return Recover(no, tokens, missing, digests)

    def _request(self, no: int, message: _Incoming, lost: list[int], now: float) -> list[Action]:
        t = self.timing
        if any(message.asked[n] >= t.max_requests for n in lost):
            self._finish(no, False)
            return [Failed(no, False, message.stats)]
        message.asked.update(lost)
        message.stats.requests += 1
        message.stats.requested_packets += len(lost)
        message.requested.update(lost)
        message.requested_at = now
        for n in lost:
            # A resent packet queues behind what the sender is still sending.
            message.last_arrival = max(now + t.answer_ms, message.last_arrival + t.frame_ms)
            message.due[n] = message.last_arrival + t.reorder_ms
        message.wake = min(message.due[n] for n in message.parts.missing_packets())
        room = max(1, self.config.frame_bytes - CONTROL_HEADER_BYTES)
        return [
            Send(encode_control(ControlPacket(no, PacketType.NACK, tuple(lost[i : i + room]))))
            for i in range(0, len(lost), room)
        ]

    def _finish(self, no: int, delivered: bool) -> None:
        del self._in[no]
        self._finished[no] = delivered
        if len(self._finished) > REMEMBERED:
            del self._finished[next(iter(self._finished))]

    @staticmethod
    def _ack(no: int) -> Send:
        return Send(encode_control(ControlPacket(no, PacketType.ACK)))
