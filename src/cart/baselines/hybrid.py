"""CART + FEC (A7): parity packets first, the language model when more is lost than they can replace.

There are no digests. A lost token is tied to the others by the parity that did arrive, and
that tells right guesses from wrong ones. Example with two lost packets and one parity packet:
for every slot the receiver knows  f1*a + f2*b = c  with both tokens a and b missing. A guess
for a gives b, and the pair is only plausible if the model finds both likely.

Layout: the message's tokens and then the message hash (as 4 more tokens) are dealt out to the
data packets in turn. Each packet is rotated by a different amount, so that the tokens of one
equation are far apart in the text. Parity packets are Reed-Solomon over the data packets.
A guess is accepted only if the hash of the whole message fits, so it is never knowingly wrong.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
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
from ..core.packetizer import MAX_NUMBER
from ..interface import MESSAGE_HASH_BYTES, message_hash
from . import erasure
from .plain import Budget, PlainFormat, PlainReassembly, Tokens, digest_budget

HASH_TOKENS = MESSAGE_HASH_BYTES // TOKEN_BYTES
MIN_CHECK_BITS = 48  # how much of the message hash must be left to check a guess with


def hash_tokens_of(ids: Sequence[int]) -> list[int]:
    return decode_tokens(message_hash(ids))


class Slots:
    """Which position of the message is in which slot of which data packet.

    Positions from `tokens` on are the message hash. None is padding, sent as 0.
    """

    def __init__(self, tokens: int, packet_tokens: int) -> None:
        self.tokens = tokens
        length = tokens + HASH_TOKENS
        self.packets = math.ceil(length / packet_tokens)
        self.size = math.ceil(length / self.packets)
        self.of: list[list[int | None]] = []
        for d in range(self.packets):
            turn = d * self.size // self.packets
            places = [d + self.packets * ((j + turn) % self.size) for j in range(self.size)]
            self.of.append([p if p < length else None for p in places])


@dataclass(frozen=True)
class HybridFormat:
    parity: Budget = digest_budget
    frame_bytes: int = 85
    # Largest share of the packets the model may have to make up for, after parity. Measured with
    # the real model on tuning data (20 Dec 2026): 97% solved up to 0.4, 24% above it.
    max_guessed: float = 0.4

    @property
    def packet_tokens(self) -> int:
        return (self.frame_bytes - PLAIN_HEADER_BYTES) // TOKEN_BYTES

    def packetize(self, message_no: int, tokens: Tokens) -> list[bytes]:
        if not tokens:
            raise ValueError("empty message")
        ids = [t for t, _ in tokens]
        slots = Slots(len(ids), self.packet_tokens)
        parity = self.parity(tokens, slots.packets, self.frame_bytes)
        if len(ids) > 0xFFFF or slots.packets + parity > MAX_NUMBER:
            raise ValueError(f"message too long: {len(ids)} tokens")
        all_ = ids + hash_tokens_of(ids)
        bodies = [encode_tokens(0 if p is None else all_[p] for p in row) for row in slots.of]
        bodies += erasure.encode("rs", bodies, parity)
        return [
            encode_plain(Header(message_no, PacketType.PLAIN, i, 0, len(ids), 0, parity), body)
            for i, body in enumerate(bodies)
        ]

    def reassembly(self, first: DataPacket) -> HybridReassembly:
        return HybridReassembly(first, self)


@dataclass(frozen=True)
class Equations:
    """Everything the receiver knows about the lost tokens of one message.

    columns holds one (lost, sums) pair per slot. lost: (data packet, position) of the missing
    tokens. sums: for each parity packet in `parities`, what their products must add up to.
    """

    tokens: list[int | None]  # the message without its hash
    hash_tokens: list[int | None]
    lost_packets: list[int]
    parities: list[int]
    columns: list[tuple[list[tuple[int, int]], list[int]]]
    slots: Slots


class HybridReassembly(PlainReassembly):
    """PlainReassembly with the tokens dealt out, a message hash, and equations for the model."""

    def __init__(self, first: DataPacket, config: HybridFormat) -> None:
        self._slots = Slots(first.header.total_tokens or 1, config.packet_tokens)
        sizes = [self._slots.size * TOKEN_BYTES] * self._slots.packets
        self._max_guessed = config.max_guessed
        self._filled: set[int] = set()
        super().__init__(first, PlainFormat(config.packet_tokens, config.parity), sizes)

    def clear(self) -> None:
        super().clear()
        self._filled.clear()

    def add(self, packet: DataPacket) -> bool:
        new = super().add(packet)
        self._filled.discard(packet.header.packet_no)
        return new

    @property
    def received(self) -> int:
        return len(self._bodies) - len(self._filled)

    def _rows(self) -> dict[int, list[int]]:
        return {i: decode_tokens(body) for i, body in self._bodies.items()}

    def recoverable(self, lost: Sequence[int]) -> bool:
        """Not without any parity left, nor if too much must be guessed or too little checked."""
        data = self._slots.packets
        gone = [i for i in range(data) if i in lost and i not in self._bodies]
        parities = sum(i not in lost or i in self._bodies for i in range(data, self.packet_count))
        if not parities or len(gone) - parities > self._max_guessed * data:
            return False
        hidden = [0] * self._slots.size  # unknown hash tokens per slot
        for d in gone:
            for j, p in enumerate(self._slots.of[d]):
                hidden[j] += p is not None and p >= self.total_tokens
        unchecked = sum(max(0, h - parities) for h in hidden)
        return (HASH_TOKENS - unchecked) * TOKEN_BYTES * 8 >= MIN_CHECK_BITS

    def recover_input(self) -> tuple[list[int | None], dict[int, list[int]], dict[int, bytes]]:
        e = self.equations()
        missing = {d: [p for p in self._slots.of[d] if p is not None and p < self.total_tokens]
                   for d in e.lost_packets}
        return e.tokens, missing, {}

    def equations(self) -> Equations:
        slots, rows = self._slots, self._rows()
        known: list[int | None] = [None] * (self.total_tokens + HASH_TOKENS)
        for d in range(slots.packets):
            if d in rows:
                for p, t in zip(slots.of[d], rows[d]):
                    if p is not None:
                        known[p] = t
        lost = [d for d in range(slots.packets) if d not in rows]
        parities = [i for i in range(slots.packets, self.packet_count) if i in rows]
        columns = []
        for j in range(slots.size):
            unknown = [(d, p) for d in lost if (p := slots.of[d][j]) is not None]
            sums = []
            for q in parities:
                total = rows[q][j]
                for d in range(slots.packets):
                    if d in rows:
                        total ^= erasure.times(erasure.rs_factor(q, d), rows[d][j])
                sums.append(total)
            if unknown:
                columns.append((unknown, sums))
        n = self.total_tokens
        return Equations(known[:n], known[n:], lost, parities, columns, slots)

    def fill(self, packet: int, ids: Sequence[int]) -> bool:
        """Put a recovered data packet in place, as sent: padding and hash tokens included."""
        if packet in self._bodies or len(ids) != self._slots.size:
            return False
        self._bodies[packet] = encode_tokens(ids)
        self._filled.add(packet)
        return True

    def drop_recovered(self) -> int:
        for packet in self._filled:
            del self._bodies[packet]
        count = len(self._filled)
        self._filled.clear()
        return count

    def _known(self) -> list[int] | None:
        """Message and hash tokens, or None while too much is missing."""
        if self.missing_packets():
            return None
        data, bodies = self._slots.packets, self._bodies
        if any(i not in bodies for i in range(data)):
            bodies = bodies | erasure.decode("rs", bodies, data, self._parity)
        out = [0] * (self.total_tokens + HASH_TOKENS)
        for d in range(data):
            for p, t in zip(self._slots.of[d], decode_tokens(bodies[d])):
                if p is not None:
                    out[p] = t
        return out

    def tokens(self) -> list[int] | None:
        known = self._known()
        return None if known is None else known[: self.total_tokens]

    def verified(self) -> bool:
        known = self._known()
        return known is not None and hash_tokens_of(known[: self.total_tokens]) == known[self.total_tokens :]
