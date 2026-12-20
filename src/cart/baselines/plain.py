"""Packet format of the rivals: token ids in message order, optionally with parity packets.

Nothing that only CART needs is sent: no digests, no message hash, no separate exact packets.
Without prediction there is no wrong text to guard against; a frame arrives intact or not at all.
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from ..core.packet import (
    PLAIN_HEADER_BYTES,
    TOKEN_BYTES,
    DataPacket,
    Header,
    PacketType,
    decode_tokens,
    encode_plain,
    encode_tokens,
)
from ..core.packetizer import MAX_NUMBER, PacketConfig
from ..interface import DIGEST_BYTES
from . import erasure

Tokens = Sequence[tuple[int, bool]]
Budget = Callable[[Tokens, int, int], int]  # tokens, data packets, bytes of a full packet -> parity


def no_parity(tokens: Tokens, data_packets: int, packet_bytes: int) -> int:
    return 0


def digest_budget(tokens: Tokens, data_packets: int, packet_bytes: int) -> int:
    """Parity for about as many bytes as CART spends on digests, but at least one packet."""
    text = sum(not exact for _, exact in tokens)
    digests = math.ceil(text / PacketConfig().block_tokens) * DIGEST_BYTES
    return max(1, round(digests / packet_bytes))


def cart_frames(tokens: Tokens, data_packets: int, packet_bytes: int) -> int:
    """Parity until the message takes as many frames as with CART, but at least one packet."""
    return max(1, len(PacketConfig().packetize(0, tokens)) - data_packets)


@dataclass(frozen=True)
class PlainFormat:
    """packet_tokens None: the whole message in one packet, which the link cuts into frames."""

    packet_tokens: int | None = None
    parity: Budget = no_parity
    code: str = "rs"
    frame_bytes: int = 85

    def packetize(self, message_no: int, tokens: Tokens) -> list[bytes]:
        if not tokens:
            raise ValueError("empty message")
        ids = [t for t, _ in tokens]
        size = self.packet_tokens or len(ids)
        data = [encode_tokens(ids[i : i + size]) for i in range(0, len(ids), size)]
        full = PLAIN_HEADER_BYTES + size * TOKEN_BYTES
        parity = self.parity(tokens, len(data), full)
        if len(ids) > 0xFFFF or len(data) + parity > MAX_NUMBER:
            raise ValueError(f"message too long: {len(ids)} tokens")
        if parity:
            data += erasure.encode(self.code, data, parity)
        return [
            encode_plain(Header(message_no, PacketType.PLAIN, i, 0, len(ids), 0, parity), body)
            for i, body in enumerate(data)
        ]

    def reassembly(self, first: DataPacket) -> PlainReassembly:
        return PlainReassembly(first, self)


class PlainReassembly:
    """Same role as cart.core.packetizer.Reassembly, without anything to recover."""

    def __init__(
        self, first: DataPacket, config: PlainFormat, data_sizes: list[int] | None = None
    ) -> None:
        """data_sizes: body bytes of every data packet, if not simply filled one after another."""
        h = first.header
        if h.type != PacketType.PLAIN or not h.total_tokens:
            raise ValueError("not a plain packet")
        self._shape = (h.message_no, h.type, h.total_tokens, h.parity_packets)
        self._code = config.code
        self.total_tokens = h.total_tokens
        if data_sizes is None:
            size = config.packet_tokens or h.total_tokens
            starts = range(0, h.total_tokens, size)
            data_sizes = [min(size, h.total_tokens - s) * TOKEN_BYTES for s in starts]
        self._sizes = list(data_sizes)
        self.packet_count = len(self._sizes) + h.parity_packets
        if self.packet_count > MAX_NUMBER:
            raise ValueError("impossible packet count")
        self._sizes += [self._sizes[0]] * h.parity_packets
        self._parity = h.parity_packets
        self._groups = erasure.groups(config.code, self.packet_count - self._parity, self._parity)
        self.sent = self.packet_count
        self.last_places = list(range(self.packet_count))
        self.clear()
        self.add(first)

    def clear(self) -> None:
        self._bodies: dict[int, bytes] = {}

    def add(self, packet: DataPacket) -> bool:
        h = packet.header
        if (h.message_no, h.type, h.total_tokens, h.parity_packets) != self._shape:
            raise ValueError("packet belongs to another message")
        if h.packet_no >= self.packet_count or len(packet.body) != self._sizes[h.packet_no]:
            raise ValueError("packet does not match the message")
        new = h.packet_no not in self._bodies
        self._bodies[h.packet_no] = packet.body
        return new

    @property
    def received(self) -> int:
        return len(self._bodies)

    def missing_packets(self) -> list[int]:
        """Missing packets of groups that parity cannot complete yet."""
        out: list[int] = []
        for data, parity in self._groups:
            missing = [i for i in data + parity if i not in self._bodies]
            if len(missing) > len(parity):
                out += missing
        return sorted(out)

    def to_request(self, lost: list[int]) -> list[int]:
        """Only as many per group as parity cannot replace, data packets first."""
        out: list[int] = []
        for data, parity in self._groups:
            group = [i for i in data + parity if i in lost]
            out += group[: max(0, len(group) - len(parity))]
        return sorted(out)

    def recoverable(self, lost: list[int]) -> bool:
        return False

    def equations(self) -> object:
        return None

    def drop_recovered(self) -> int:
        return 0

    def tokens(self) -> list[int] | None:
        if self.missing_packets():
            return None
        data = self.packet_count - self._parity
        bodies = self._bodies
        if any(i not in bodies for i in range(data)):
            bodies = bodies | erasure.decode(self._code, bodies, data, self._parity)
        return decode_tokens(b"".join(bodies[i][: self._sizes[i]] for i in range(data)))

    def verified(self) -> bool:
        return self.tokens() is not None
