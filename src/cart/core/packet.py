"""Wire format: bytes of every CART packet. Layout rules are in packetizer.py.

Data packets start with a 9-byte header. All numbers are big-endian.

    message no 2 | type 1 | packet no 1 | exact packets 1 | total tokens 2 | exact tokens 2

The top bit of the type says that the 8-byte message hash follows the header. The next bit
asks the receiver to answer: the sender sets it when it has heard nothing back. Then:

    TEXT   digests of another packet's blocks (4 each), then this packet's token ids (2 each)
    EXACT  runs of exact tokens: start position 2 | length 1 | token ids (2 each)

Control packets have a 3-byte header (message no, type):

    NACK   packet numbers to send again (1 each)
    ACK    nothing more
"""
from __future__ import annotations

import struct
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import IntEnum

from ..interface import MAX_TOKEN_ID, MESSAGE_HASH_BYTES

_HEADER = struct.Struct(">HBBBHH")
_CONTROL = struct.Struct(">HB")
_RUN = struct.Struct(">HB")
HEADER_BYTES = _HEADER.size
RUN_BYTES = _RUN.size
TOKEN_BYTES = 2
MAX_RUN = 255
_HASH_FLAG = 0x80
_ANSWER_FLAG = 0x40


class PacketType(IntEnum):
    TEXT = 0
    EXACT = 1
    NACK = 2
    ACK = 3


@dataclass(frozen=True)
class Header:
    """Present in every data packet, so any one of them describes the whole message."""

    message_no: int
    type: PacketType
    packet_no: int
    exact_packets: int  # exact packets have the lowest numbers: 0 .. exact_packets - 1
    total_tokens: int
    exact_tokens: int


@dataclass(frozen=True)
class DataPacket:
    header: Header
    message_hash: bytes | None
    body: bytes
    wants_answer: bool = False


@dataclass(frozen=True)
class ControlPacket:
    message_no: int
    type: PacketType
    packet_nos: tuple[int, ...] = ()


def encode_tokens(ids: Iterable[int]) -> bytes:
    ids = list(ids)
    if any(not 0 <= i <= MAX_TOKEN_ID for i in ids):
        raise ValueError("token id does not fit in 2 bytes")
    return struct.pack(f">{len(ids)}H", *ids)


def decode_tokens(data: bytes) -> list[int]:
    if len(data) % TOKEN_BYTES:
        raise ValueError("odd number of token bytes")
    return list(struct.unpack(f">{len(data) // TOKEN_BYTES}H", data))


def encode_runs(runs: Iterable[tuple[int, Sequence[int]]]) -> bytes:
    return b"".join(_RUN.pack(start, len(ids)) + encode_tokens(ids) for start, ids in runs)


def decode_runs(data: bytes) -> list[tuple[int, list[int]]]:
    runs, at = [], 0
    while at < len(data):
        if at + RUN_BYTES > len(data):
            raise ValueError("cut-off exact run")
        start, length = _RUN.unpack_from(data, at)
        at += RUN_BYTES
        end = at + length * TOKEN_BYTES
        if not length or end > len(data):
            raise ValueError("cut-off or empty exact run")
        runs.append((start, decode_tokens(data[at:end])))
        at = end
    return runs


def encode_data(h: Header, body: bytes, message_hash: bytes | None = None) -> bytes:
    kind = h.type | (_HASH_FLAG if message_hash else 0)
    head = _HEADER.pack(
        h.message_no, kind, h.packet_no, h.exact_packets, h.total_tokens, h.exact_tokens
    )
    return head + (message_hash or b"") + body


def request_answer(data: bytes) -> bytes:
    """The same data packet, asking the receiver to answer it."""
    return data[:2] + bytes([data[2] | _ANSWER_FLAG]) + data[3:]


def encode_control(p: ControlPacket) -> bytes:
    return _CONTROL.pack(p.message_no, p.type) + bytes(p.packet_nos)


def decode(data: bytes) -> DataPacket | ControlPacket:
    """Parse any packet. Raises ValueError if it is malformed."""
    if len(data) < _CONTROL.size:
        raise ValueError("packet too short")
    message_no, kind = _CONTROL.unpack_from(data)
    type_ = PacketType(kind & ~(_HASH_FLAG | _ANSWER_FLAG))
    if type_ in (PacketType.NACK, PacketType.ACK):
        return ControlPacket(message_no, type_, tuple(data[_CONTROL.size :]))
    at = HEADER_BYTES + (MESSAGE_HASH_BYTES if kind & _HASH_FLAG else 0)
    if len(data) < at:
        raise ValueError("packet too short")
    _, _, *rest = _HEADER.unpack_from(data)
    header = Header(message_no, type_, *rest)
    return DataPacket(header, data[HEADER_BYTES:at] or None, data[at:], bool(kind & _ANSWER_FLAG))
