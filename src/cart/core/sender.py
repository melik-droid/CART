"""Sender: keeps every message until it is acknowledged, and resends what is asked for."""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from .events import Acked, Action, Failed, Send, SendStats, Timing
from .packet import ControlPacket, PacketType, decode, request_answer
from .packetizer import PacketConfig, hash_packets, packetize

MESSAGE_NUMBERS = 0x10000
_EPS = 1e-6


@dataclass
class _Outgoing:
    packets: list[bytes]  # by packet number
    probe: int  # the packet sent when nothing is heard back
    timeout: float = 0.0
    silent: int = 0  # probes since the last answer
    sent_at: dict[int, float] = field(default_factory=dict)  # packet number -> when it left
    stats: SendStats = field(default_factory=SendStats)


class Sender:
    def __init__(
        self,
        config: PacketConfig = PacketConfig(),
        timing: Timing = Timing(),
        first_message_no: int = 0,
    ) -> None:
        self.config = config
        self.timing = timing
        self._next_no = first_message_no % MESSAGE_NUMBERS
        self._out: dict[int, _Outgoing] = {}
        self._link_free = 0.0  # when the frames sent so far have left, by our own estimate

    def send(self, tokens: Sequence[tuple[int, bool]], now: float) -> tuple[int, list[Action]]:
        """Start a message. Returns its number and the packets to send."""
        if len(self._out) >= MESSAGE_NUMBERS:
            raise RuntimeError("too many unacknowledged messages")
        while self._next_no in self._out:
            self._next_no = (self._next_no + 1) % MESSAGE_NUMBERS
        no = self._next_no
        in_order = packetize(no, tokens, self.config)
        self._next_no = (no + 1) % MESSAGE_NUMBERS

        numbers = [decode(p).header.packet_no for p in in_order]
        count = max(numbers) + 1
        exact = decode(in_order[0]).header.exact_packets
        message = _Outgoing(in_order[:count], min(hash_packets(exact, count)))
        self._out[no] = message
        actions = [self._transmit(message, n, now) for n in numbers]
        self._wait(message)
        return no, actions

    def on_control(self, packet: ControlPacket, now: float) -> list[Action]:
        message = self._out.get(packet.message_no)
        if message is None:
            return []  # already acknowledged, or given up
        if packet.type == PacketType.ACK:
            del self._out[packet.message_no]
            return [Acked(packet.message_no, message.stats)]
        message.silent = 0
        actions: list[Action] = []
        for n in dict.fromkeys(packet.packet_nos):
            # A request that crossed this packet on the way was made before it could arrive.
            if n < len(message.packets) and now + _EPS >= message.sent_at[n] + self.timing.rtt_ms:
                actions.append(self._transmit(message, n, now))
                message.stats.resent_packets += 1
        if actions:
            self._wait(message)
        return actions

    def next_timeout(self) -> float | None:
        return min((m.timeout for m in self._out.values()), default=None)

    def on_timer(self, now: float) -> list[Action]:
        """No answer in time: the message, the NACK or the ACK was lost. Ask with one packet."""
        actions: list[Action] = []
        for no, message in list(self._out.items()):
            if message.timeout > now + _EPS:
                continue
            if message.silent >= self.timing.max_probes:
                del self._out[no]
                actions.append(Failed(no, True, message.stats))
                continue
            actions.append(self._transmit(message, message.probe, now, probe=True))
            message.stats.probes += 1
            message.stats.first_probe_at = min(message.stats.first_probe_at, now)
            message.silent += 1
            self._wait(message)
        return actions

    def _transmit(self, message: _Outgoing, n: int, now: float, probe: bool = False) -> Send:
        data = request_answer(message.packets[n]) if probe else message.packets[n]
        frames = math.ceil(len(data) / self.timing.frame_bytes)
        self._link_free = max(self._link_free, now) + frames * self.timing.frame_ms
        message.sent_at[n] = self._link_free
        message.stats.packets += 1
        message.stats.bytes += len(data)
        return Send(data)

    def _wait(self, message: _Outgoing) -> None:
        """Expect an answer some time after the last frame left; longer after every probe."""
        t = self.timing
        patience = t.answer_ms + t.reorder_ms + t.recover_ms
        message.timeout = self._link_free + patience * 2**message.silent
