"""Candidate search checked against block digests, and the real recover() (B5).

Each lost block's candidate combinations are tried from the most likely down, and a
combination is accepted only when its digest matches. Search time is not measured: it is
the number of tries times a fixed cost, so a repeated run gives the same result.
"""
from __future__ import annotations

import heapq
import math
from collections.abc import Sequence
from dataclasses import dataclass

from .. import interface
from ..interface import Result

TRY_MS = 0.0091  # one digest try in ms; measured on the Colab T4 VM CPU, 19 Dec 2026 (0.0089 and 0.0093)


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


class LMRecoverer:
    """interface.Recoverer with a masked LM: search, fill what was found, run the model again."""

    def __init__(
        self,
        lm,
        max_tries: int = 3000,
        max_passes: int = 4,
        try_ms: float = TRY_MS,
        digest_bytes: int = 4,
    ) -> None:
        self.lm = lm  # anything with predict(tokens, positions, history) -> Prediction
        self.max_tries = max_tries
        self.max_passes = max_passes
        self.try_ms = try_ms
        self.digest_bytes = digest_bytes
        self.last: dict[int, list[Found]] = {}  # per block, one Found per pass it was searched in

    def recover(
        self,
        tokens: Sequence[int | None],
        missing: dict[int, list[int]],
        history: Sequence[str],
        digests: dict[int, bytes],
    ) -> dict[int, Result]:
        filled = list(tokens)
        left = sorted(b for b in missing if b in digests)
        found: dict[int, Result] = {}
        self.last = {b: [] for b in left}
        clock = 0.0
        for _ in range(self.max_passes):
            if not left:
                break
            # Every unknown token is masked, also those of blocks that cannot be searched.
            positions = [i for i, t in enumerate(filled) if t is None]
            prediction = self.lm.predict(filled, positions, history)
            clock += prediction.elapsed_ms
            at = {p: i for i, p in enumerate(positions)}
            still = []
            for block in left:
                where = missing[block]
                f = search(
                    [prediction.candidates[at[p]] for p in where],
                    block,
                    digests[block],
                    self.max_tries,
                    self.digest_bytes,
                )
                self.last[block].append(f)
                clock += f.tries * self.try_ms
                if f.tokens is None:
                    still.append(block)
                    continue
                for p, t in zip(where, f.tokens):
                    filled[p] = t
                found[block] = Result(f.tokens, clock, math.exp(f.logprob))
            if len(still) == len(left):
                left = still
                break
            left = still
        out = {}
        for block in missing:
            # Not found, digest-less ones included, take the whole call's time (0 if the model never ran).
            out[block] = found.get(block, Result(None, clock, 0.0))
        return out


def lm_recovery(lm, name: str = "modernbert-large"):
    """Plug the real recoverer into Alperen's experiment runner (cart.sim.experiment.Recovery)."""
    from ..sim.experiment import Recovery

    def make(tokens: Sequence[int], seed: int) -> LMRecoverer:
        return LMRecoverer(lm)

    return Recovery(name, make)
