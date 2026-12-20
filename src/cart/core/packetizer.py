"""Splits a tokenized message into packets and puts it back together.

Two units:
  block   up to `block_tokens` text tokens with their own digest; what the LM recovers.
          Its number is the "packet number" of recover() and packet_digest() in cart.interface.
  packet  what travels in one frame: several blocks, or exact tokens.

Text tokens are dealt out to the n blocks in turn (block i gets tokens i, i+n, i+2n ...).
Blocks are sent in wide-stride order, so the blocks of one packet, and of neighbouring
packets, are far apart in the message. A packet carries the digests of the blocks of a
distant packet. Both sides compute this layout from the header alone.
"""
from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from ..interface import DIGEST_BYTES, MESSAGE_HASH_BYTES, message_hash, packet_digest
from .packet import (
    HEADER_BYTES,
    MAX_RUN,
    RUN_BYTES,
    TOKEN_BYTES,
    DataPacket,
    Header,
    PacketType,
    decode_runs,
    decode_tokens,
    encode_data,
    encode_runs,
    encode_tokens,
)

MAX_NUMBER = 255  # packet and block numbers are one byte


class Format(Protocol):
    """How messages become packets: PacketConfig for CART, PlainFormat for the rivals.

    Both sides must use the same one. `reassembly` returns a Reassembly or a class with the
    same methods.
    """

    @property
    def frame_bytes(self) -> int: ...

    def packetize(self, message_no: int, tokens: Sequence[tuple[int, bool]]) -> list[bytes]: ...

    def reassembly(self, first: DataPacket) -> Any: ...


@dataclass(frozen=True)
class PacketConfig:
    """Must be the same on both sides; it is not sent."""

    frame_bytes: int = 85
    block_tokens: int = 8
    blocks_per_packet: int = 3
    exact_copies: int = 2
    digest_distance: int | None = None  # packets between a block and its digest; None: half the message

    def __post_init__(self) -> None:
        if min(self.block_tokens, self.blocks_per_packet, self.exact_copies) < 1:
            raise ValueError(f"invalid packet config: {self}")
        if self.digest_distance is not None and self.digest_distance < 1:
            raise ValueError("digest_distance must be at least 1")
        block = DIGEST_BYTES + self.block_tokens * TOKEN_BYTES
        largest = HEADER_BYTES + MESSAGE_HASH_BYTES + self.blocks_per_packet * block
        if max(largest, self.exact_overhead + TOKEN_BYTES) > self.frame_bytes:
            raise ValueError(f"packets do not fit in a {self.frame_bytes}-byte frame: {self}")

    def packetize(self, message_no: int, tokens: Sequence[tuple[int, bool]]) -> list[bytes]:
        return packetize(message_no, tokens, self)

    def reassembly(self, first: DataPacket) -> Reassembly:
        return Reassembly(first, self)

    @property
    def exact_overhead(self) -> int:
        return HEADER_BYTES + MESSAGE_HASH_BYTES + RUN_BYTES


def wide_stride(n: int) -> int:
    """Step coprime with n that keeps any 5 consecutively sent blocks furthest apart."""
    if n <= 2:
        return 1

    def apart(x: int) -> int:
        return min(x % n, -x % n)

    steps = (s for s in range(1, n) if math.gcd(s, n) == 1)
    return max(steps, key=lambda s: (min(apart(s * k) for k in range(1, min(5, n))), apart(s)))


class Layout:
    """Which text token is in which block, and which block and digest in which packet."""

    def __init__(self, text_tokens: int, config: PacketConfig) -> None:
        self.text_tokens = text_tokens
        self.blocks = math.ceil(text_tokens / config.block_tokens)
        step = wide_stride(self.blocks)
        order = [i * step % self.blocks for i in range(self.blocks)]
        size = config.blocks_per_packet
        self.packets = [order[i : i + size] for i in range(0, self.blocks, size)]
        half = len(self.packets) // 2
        self._distance = min(config.digest_distance or half, half)

    def tokens_of(self, block: int) -> range:
        """Indices among the text tokens."""
        return range(block, self.text_tokens, self.blocks)

    def digests_in(self, packet: int) -> list[int]:
        """Blocks whose digests this text packet carries (none if it is the only one)."""
        if len(self.packets) < 2:
            return []
        return self.packets[(packet + self._distance) % len(self.packets)]


def _exact_runs(tokens: Sequence[tuple[int, bool]]) -> list[tuple[int, list[int]]]:
    runs: list[tuple[int, list[int]]] = []
    for i, (token, exact) in enumerate(tokens):
        if not exact:
            continue
        if runs and runs[-1][0] + len(runs[-1][1]) == i:
            runs[-1][1].append(token)
        else:
            runs.append((i, [token]))
    return runs


def _pack_runs(runs: list[tuple[int, list[int]]], room: int) -> list[list[tuple[int, list[int]]]]:
    """Fill packets with `room` body bytes one after another, cutting runs where needed."""
    packets: list[list[tuple[int, list[int]]]] = []
    left = 0
    for start, ids in runs:
        while ids:
            fits = min((left - RUN_BYTES) // TOKEN_BYTES, MAX_RUN)
            if fits < 1:
                packets.append([])
                left = room
                continue
            part, ids = ids[:fits], ids[fits:]
            packets[-1].append((start, part))
            start += len(part)
            left -= RUN_BYTES + len(part) * TOKEN_BYTES
    return packets


def hash_packets(exact_packets: int, packet_count: int) -> set[int]:
    """The two packets, far apart, that carry the message hash; text packets if there are any."""
    first = exact_packets if packet_count > exact_packets else 0
    return {first, first + (packet_count - first) // 2}


def packetize(
    message_no: int, tokens: Sequence[tuple[int, bool]], config: PacketConfig = PacketConfig()
) -> list[bytes]:
    """Packets of one message in sending order: exact packets, text packets, exact copies.

    tokens is the output of Tokenizer.tokenize_message. A packet's number is its first
    position in the list; copies have the number, and all bytes, of the original.
    """
    if not tokens:
        raise ValueError("empty message")
    ids = [t for t, _ in tokens]
    text = [t for t, exact in tokens if not exact]
    layout = Layout(len(text), config)
    room = config.frame_bytes - HEADER_BYTES - MESSAGE_HASH_BYTES
    exact = _pack_runs(_exact_runs(tokens), room)
    count = len(exact) + len(layout.packets)
    if len(ids) > 0xFFFF or max(count, layout.blocks) > MAX_NUMBER:
        raise ValueError(f"message too long: {len(ids)} tokens")

    with_hash = hash_packets(len(exact), count)
    digest_of_message = message_hash(ids)

    def build(type_: PacketType, number: int, body: bytes) -> bytes:
        header = Header(
            message_no, type_, number, len(exact), len(ids), len(ids) - len(text)
        )
        return encode_data(header, body, digest_of_message if number in with_hash else None)

    blocks = [[text[i] for i in layout.tokens_of(b)] for b in range(layout.blocks)]
    exact_out = [build(PacketType.EXACT, i, encode_runs(r)) for i, r in enumerate(exact)]
    text_out = []
    for i, members in enumerate(layout.packets):
        digests = b"".join(packet_digest(b, blocks[b]) for b in layout.digests_in(i))
        body = digests + b"".join(encode_tokens(blocks[b]) for b in members)
        text_out.append(build(PacketType.TEXT, len(exact) + i, body))
    return exact_out + text_out + exact_out * (config.exact_copies - 1)


class Reassembly:
    """Collects the packets of one message, in any order, with duplicates."""

    def __init__(self, first: DataPacket, config: PacketConfig = PacketConfig()) -> None:
        h = first.header
        if h.type not in (PacketType.TEXT, PacketType.EXACT):
            raise ValueError("not a CART packet")
        if not 0 < h.total_tokens >= h.exact_tokens:
            raise ValueError("impossible token counts")
        self.message_no = h.message_no
        self.total_tokens = h.total_tokens
        self.exact_tokens = h.exact_tokens
        self.exact_packets = h.exact_packets
        self.layout = Layout(h.total_tokens - h.exact_tokens, config)
        self.packet_count = h.exact_packets + len(self.layout.packets)
        # Place of each packet's last copy in the sending order, and how many packets that makes.
        repeats = (config.exact_copies - 1) * h.exact_packets
        self.sent = self.packet_count + repeats
        self.last_places = [
            i + self.sent - h.exact_packets if repeats and i < h.exact_packets else i
            for i in range(self.packet_count)
        ]
        self.clear()
        self.add(first)

    def clear(self) -> None:
        """Forget everything received; only the shape of the message stays."""
        self.message_hash: bytes | None = None
        self.digests: dict[int, bytes] = {}
        self._received: set[int] = set()
        self._exact: dict[int, int] = {}  # position in message -> token
        self._blocks: dict[int, list[int]] = {}
        self._recovered: set[int] = set()  # blocks that came from fill()

    def add(self, packet: DataPacket) -> bool:
        """Store a packet; False if it was already here. Raises ValueError if it does not fit."""
        h = packet.header
        same = (self.message_no, self.total_tokens, self.exact_tokens, self.exact_packets)
        if (h.message_no, h.total_tokens, h.exact_tokens, h.exact_packets) != same:
            raise ValueError("packet belongs to another message")
        is_exact = h.type == PacketType.EXACT
        if h.packet_no >= self.packet_count or is_exact != (h.packet_no < self.exact_packets):
            raise ValueError("packet number does not match the message")
        if h.packet_no in self._received:
            return False
        if is_exact:
            found = {s + i: t for s, ids in decode_runs(packet.body) for i, t in enumerate(ids)}
            if max(found, default=0) >= self.total_tokens:
                raise ValueError("exact token outside the message")
            self._exact.update(found)
        else:
            self._add_text(h.packet_no - self.exact_packets, packet.body)
        self._received.add(h.packet_no)
        self.message_hash = self.message_hash or packet.message_hash
        return True

    def _add_text(self, index: int, body: bytes) -> None:
        members, digests = self.layout.packets[index], self.layout.digests_in(index)
        sizes = [len(self.layout.tokens_of(b)) for b in members]
        cut = len(digests) * DIGEST_BYTES
        if len(body) != cut + sum(sizes) * TOKEN_BYTES:
            raise ValueError("wrong text packet length")
        for i, block in enumerate(digests):
            self.digests[block] = body[i * DIGEST_BYTES : (i + 1) * DIGEST_BYTES]
        ids = decode_tokens(body[cut:])
        for block, size in zip(members, sizes):
            self._blocks[block], ids = ids[:size], ids[size:]
            self._recovered.discard(block)

    @property
    def received(self) -> int:
        """Number of different packets received."""
        return len(self._received)

    @property
    def positions_known(self) -> bool:
        """Where text tokens belong is only known once every exact token is here."""
        return len(self._exact) == self.exact_tokens

    def missing_packets(self) -> list[int]:
        """Packets that still carry something new. One whose blocks were all recovered does not."""
        out = [] if self.positions_known else [
            i for i in range(self.exact_packets) if i not in self._received
        ]
        for i, members in enumerate(self.layout.packets):
            if any(b not in self._blocks for b in members):
                out.append(self.exact_packets + i)
        return out

    def to_request(self, lost: list[int]) -> list[int]:
        """Which of the lost packets must be sent again: all of them."""
        return lost

    def recoverable(self, lost: Collection[int]) -> bool:
        """Could recovery alone replace the `lost` packets?

        Not if one of them is exact, if the digest of a lost block is lost too, or if no
        packet with the message hash is left to check the result.
        """
        if any(i < self.exact_packets for i in lost):
            return False
        if self.message_hash is None and hash_packets(self.exact_packets, self.packet_count) <= set(lost):
            return False
        wanted = {
            b for i in lost for b in self.layout.packets[i - self.exact_packets]
            if b not in self._blocks and b not in self.digests
        }
        for i in range(len(self.layout.packets)):
            if self.exact_packets + i not in lost:
                wanted.difference_update(self.layout.digests_in(i))
        return not wanted

    def recover_input(self) -> tuple[list[int | None], dict[int, list[int]], dict[int, bytes]]:
        """`tokens`, `missing` and `digests` arguments of Recoverer.recover.

        Only valid when positions_known.
        """
        if not self.positions_known:
            raise ValueError("exact tokens are missing")
        places = [i for i in range(self.total_tokens) if i not in self._exact]
        tokens: list[int | None] = [self._exact.get(i) for i in range(self.total_tokens)]
        missing = {}
        for block in range(self.layout.blocks):
            at = [places[i] for i in self.layout.tokens_of(block)]
            if block in self._blocks:
                for p, t in zip(at, self._blocks[block]):
                    tokens[p] = t
            else:
                missing[block] = at
        return tokens, missing, {b: self.digests[b] for b in missing if b in self.digests}

    def equations(self) -> None:
        """CART checks its guesses with digests, not with parity."""
        return None

    def fill(self, block: int, ids: Sequence[int]) -> bool:
        """Put a recovered block in place; False if it does not match its digest."""
        if len(ids) != len(self.layout.tokens_of(block)):
            return False
        if packet_digest(block, ids) != self.digests.get(block):
            return False
        self._blocks[block] = list(ids)
        self._recovered.add(block)
        return True

    def drop_recovered(self) -> int:
        """Take recovered blocks out again, because the message hash is wrong. Returns how many."""
        for block in self._recovered:
            del self._blocks[block]
        count = len(self._recovered)
        self._recovered.clear()
        return count

    def tokens(self) -> list[int] | None:
        """The whole message, or None while something is missing."""
        if self.missing_packets():
            return None
        return [t for t in self.recover_input()[0] if t is not None]

    def verified(self) -> bool:
        """True if the message is complete and matches the message hash."""
        tokens = self.tokens()
        return tokens is not None and message_hash(tokens) == self.message_hash
