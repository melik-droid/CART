"""Erasure codes: parity packets that replace lost packets. Pure Python, small messages only.

Packets are split into groups; a group with r parity packets survives any r losses.

    xor  one group per parity packet, data packets dealt out in turn, so that neighbouring
         packets are in different groups (parity = XOR of the group)
    rs   one group with all parity packets: Reed-Solomon code with a Cauchy matrix over GF(256)
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence

CODES = ("xor", "rs")

_EXP = [1] * 510
for _i in range(1, 510):
    _x = _EXP[_i - 1] << 1
    _EXP[_i] = _x ^ 0x11D if _x & 0x100 else _x
_LOG = [0] * 256
for _i in range(255):
    _LOG[_EXP[_i]] = _i


def _mul(a: int, b: int) -> int:
    return _EXP[_LOG[a] + _LOG[b]] if a and b else 0


def _inverse(a: int) -> int:
    return _EXP[255 - _LOG[a]]


_TIMES = [bytes(_mul(c, x) for x in range(256)) for c in range(256)]  # for bytes.translate


def _add_scaled(total: bytes, factor: int, data: bytes) -> bytes:
    scaled = data.translate(_TIMES[factor])
    return (int.from_bytes(total) ^ int.from_bytes(scaled)).to_bytes(len(total))


def groups(code: str, data: int, parity: int) -> list[tuple[list[int], list[int]]]:
    """(data packets, parity packets) of every group. Parity packets are numbered after data."""
    if code not in CODES or data < 1 or parity < 0 or data + parity > 256:
        raise ValueError(f"impossible code: {code}, {data} + {parity}")
    if code == "rs" or not parity:
        return [(list(range(data)), list(range(data, data + parity)))]
    return [(list(range(g, data, parity)), [data + g]) for g in range(parity)]


def _factor(code: str, parity_no: int, data_no: int) -> int:
    # Cauchy matrix: the numbers of data and parity packets are all different, so this is never 1/0
    return 1 if code == "xor" else _inverse(parity_no ^ data_no)


def times(factor: int, token: int) -> int:
    """factor * token, a 2-byte token taken byte by byte like the packets are."""
    table = _TIMES[factor]
    return table[token >> 8] << 8 | table[token & 0xFF]


def rs_factor(parity_no: int, data_no: int) -> int:
    """What data packet `data_no` is multiplied by in parity packet `parity_no`."""
    return _factor("rs", parity_no, data_no)


def inverse_matrix(rows: Sequence[Sequence[int]]) -> list[list[int]]:
    """Inverse over GF(256). Any square part of the Reed-Solomon matrix has one."""
    n = len(rows)
    work = [list(row) + [int(i == j) for j in range(n)] for i, row in enumerate(rows)]
    for c in range(n):
        pivot = next(r for r in range(c, n) if work[r][c])
        work[c], work[pivot] = work[pivot], work[c]
        scale = _inverse(work[c][c])
        work[c] = [_mul(scale, x) for x in work[c]]
        for r in range(n):
            f = work[r][c]
            if r != c and f:
                work[r] = [a ^ _mul(f, b) for a, b in zip(work[r], work[c])]
    return [row[n:] for row in work]


def encode(code: str, data: Sequence[bytes], parity: int) -> list[bytes]:
    """Parity packets, each as long as the longest data packet. Shorter ones count as 0-padded."""
    size = max(map(len, data))
    out = []
    for members, parities in groups(code, len(data), parity):
        for p in parities:
            total = bytes(size)
            for i in members:
                total = _add_scaled(total, _factor(code, p, i), data[i].ljust(size, b"\0"))
            out.append(total)
    return out


def decode(code: str, received: Mapping[int, bytes], data: int, parity: int) -> dict[int, bytes]:
    """Missing data packets, still padded. Every group must have lost at most its parity."""
    size = max(map(len, received.values()))
    out: dict[int, bytes] = {}
    for members, parities in groups(code, data, parity):
        missing = [i for i in members if i not in received]
        usable = [p for p in parities if p in received][: len(missing)]
        if len(usable) < len(missing):
            raise ValueError("too many packets lost")
        # One equation per parity packet, with the received data already subtracted.
        rows = []
        for p in usable:
            right = received[p].ljust(size, b"\0")
            for i in members:
                if i in received:
                    right = _add_scaled(right, _factor(code, p, i), received[i].ljust(size, b"\0"))
            rows.append(([_factor(code, p, i) for i in missing], right))
        for column in range(len(missing)):  # Gauss-Jordan elimination
            pivot = next(r for r in range(column, len(rows)) if rows[r][0][column])
            rows[column], rows[pivot] = rows[pivot], rows[column]
            left, right = rows[column]
            scale = _inverse(left[column])
            left, right = [_mul(scale, x) for x in left], right.translate(_TIMES[scale])
            rows[column] = (left, right)
            for r, (other_left, other_right) in enumerate(rows):
                f = other_left[column]
                if r != column and f:
                    rows[r] = (
                        [a ^ _mul(f, b) for a, b in zip(other_left, left)],
                        _add_scaled(other_right, f, right),
                    )
        out.update(zip(missing, (right for _, right in rows)))
    return out
