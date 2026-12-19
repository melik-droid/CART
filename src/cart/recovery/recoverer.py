"""Candidate search checked against block digests, and the real recover() (B5).

Each lost block's candidate combinations are tried from the most likely down, and a
combination is accepted only when its digest matches. Search time is not measured: it is
the number of tries times a fixed cost, so a repeated run gives the same result.
"""
from __future__ import annotations

import heapq
from collections.abc import Sequence
from dataclasses import dataclass

from .. import interface


@dataclass(frozen=True)
class Found:
    tokens: list[int] | None  # None if not found within max_tries
    tries: int  # combinations whose digest was computed
    logprob: float  # of the accepted combination; -inf if not found


def search(
    candidates: Sequence[dict[int, float]],
    block: int,
    digest: bytes,
    max_tries: int,
    digest_bytes: int = 4,
) -> Found:
    """Try combinations best first; accept the first whose digest prefix matches."""
    ranked = [sorted(c.items(), key=lambda kv: -kv[1]) for c in candidates]
    if any(not r for r in ranked):
        return Found(None, 0, float("-inf"))
    want = digest[:digest_bytes]
    start = (0,) * len(ranked)
    heap = [(-sum(r[0][1] for r in ranked), start)]
    seen = {start}
    tries = 0
    while heap and tries < max_tries:
        cost, ix = heapq.heappop(heap)
        ids = [ranked[a][b][0] for a, b in enumerate(ix)]
        tries += 1
        if interface.packet_digest(block, ids)[:digest_bytes] == want:
            return Found(ids, tries, -cost)
        for a, b in enumerate(ix):
            if b + 1 < len(ranked[a]):
                nx = ix[:a] + (b + 1,) + ix[a + 1 :]
                if nx not in seen:
                    seen.add(nx)
                    heapq.heappush(heap, (cost + ranked[a][b][1] - ranked[a][b + 1][1], nx))
    return Found(None, tries, float("-inf"))
