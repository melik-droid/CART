"""The model's part of CART + FEC: finds the lost tokens that fit both the text and the parity.

Works slot by slot (see hybrid.py). With one lost packet more than parity packets, guessing one
token of a slot gives all the others. Every such option is scored with the model's
probabilities; then the best options of all slots are combined, most likely first, until the
message hash fits. If that fails, the slots the model is sure of are filled in and it runs again.
"""
from __future__ import annotations

import heapq
import itertools
import math
from collections.abc import Iterator, Sequence

from ..interface import Result
from ..recovery.recoverer import LMRecoverer
from . import erasure
from .hybrid import Equations, hash_tokens_of

# Computed, not measured, so that a repeated run gives the same times (like TRY_MS in B5).
# Values: M1 Pro CPU, 20 Dec 2026, 150-token message, the slowest of three loss patterns.
OPTION_MS = 0.011  # scoring one option (0.0056 to 0.0108)
TRY_MS = 0.064  # combining and checking one whole message (0.059 to 0.064)
VOCABULARY = 50_368  # ModernBERT; a token number from here on cannot be in any message

Candidates = dict[int, float]  # token -> log probability
Option = tuple[float, dict[int, int]]  # log probability, position -> token


class ParityRecoverer(LMRecoverer):
    """recover() as before, for CART; solve() for CART + FEC. Both use the same model."""

    def __init__(
        self, lm, max_options: int = 300, sure: float = 0.98, vocabulary: int = VOCABULARY,
        max_ms: float = 600.0, **kwargs
    ) -> None:
        super().__init__(lm, **kwargs)
        self.vocabulary = vocabulary
        self.max_options = max_options  # per slot; 300 was as good as 1000 on tuning data, and faster
        self.sure = sure
        self.max_ms = max_ms  # no new pass after this long: a NACK would have been answered by now

    def solve(self, equations: Equations, history: Sequence[str]) -> dict[int, Result]:
        """One Result per lost data packet, as it was sent: all found, or all None."""
        filled = list(equations.tokens)
        open_ = [c for c in equations.columns if any(p < len(filled) for _, p in c[0])]
        clock, score = 0.0, 0.0
        for _ in range(self.max_passes):
            if clock >= self.max_ms:
                break
            positions = [i for i, t in enumerate(filled) if t is None]
            prediction = self.lm.predict(filled, positions, history)
            clock += prediction.elapsed_ms
            candidates = dict(zip(positions, prediction.candidates))
            ranked = []
            for lost, sums in open_:
                options, scored = self._options(lost, sums, equations.parities, candidates)
                clock += scored * OPTION_MS
                ranked.append(options)
            if all(ranked):
                found, tries = self._search(equations, filled, ranked)
                clock += tries * TRY_MS
                if found is not None:
                    logprob, message = found
                    return self._results(equations, message, clock, math.exp(score + logprob))
            # A slot without options may get some once the model knows more.
            best = {i: options[0] for i, options in enumerate(ranked) if options}
            certain = [i for i, o in best.items() if o[0] > math.log(self.sure)]
            if not certain:  # give the model at least something new to work with
                certain = sorted(best, key=lambda i: -best[i][0])[:1]
                if not certain or best[certain[0]][0] < math.log(0.5):
                    break
            for i in certain:
                score += best[i][0]
                for p, t in best[i][1].items():
                    filled[p] = t
            open_ = [c for i, c in enumerate(open_) if i not in set(certain)]
            if not open_:
                break
        return {d: Result(None, clock, 0.0) for d in equations.lost_packets}

    def _options(
        self,
        lost: list[tuple[int, int]],
        sums: list[int],
        parities: list[int],
        candidates: dict[int, Candidates],
    ) -> tuple[list[Option], int]:
        """What the lost text tokens of one slot can be, most likely first; and how many were scored."""
        text = [x for x in lost if x[1] in candidates]
        hidden = [x for x in lost if x[1] not in candidates]  # hash tokens: the model has no idea
        # Each equation gives one token. Hash tokens use theirs up first.
        given = min(max(0, len(sums) - len(hidden)), len(text))
        free = len(text) - given
        choices = list(itertools.combinations(range(len(text)), free))
        width = max(1, int((self.max_options / len(choices)) ** (1 / max(1, free))))
        found: dict[tuple[int, ...], float] = {}
        scored = 0
        for choice in choices:
            rest = [i for i in range(len(text)) if i not in choice]
            solved = [text[i] for i in rest] + hidden
            used = min(len(sums), len(solved))
            rows = [[erasure.rs_factor(q, d) for d, _ in solved] for q in parities[:used]]
            inverse = erasure.inverse_matrix(rows) if given else []
            tops = [
                sorted(candidates[text[i][1]].items(), key=lambda kv: -kv[1])[:width] for i in choice
            ]
            for guess in itertools.product(*tops):
                scored += 1
                values = [0] * len(text)
                logprob = 0.0
                for i, (token, lp) in zip(choice, guess):
                    values[i] = token
                    logprob += lp
                if given:
                    right = [
                        _subtract(sums[r], q, [(text[i][0], values[i]) for i in choice])
                        for r, q in enumerate(parities[:used])
                    ]
                    for i, row in zip(rest, inverse):
                        token = 0
                        for factor, value in zip(row, right):
                            token ^= erasure.times(factor, value)
                        values[i] = token
                        logprob += _logprob(candidates[text[i][1]], token)
                    if max(values) >= self.vocabulary:
                        continue
                found[tuple(values)] = logprob
        options = sorted(found.items(), key=lambda kv: -kv[1])[:100]
        if not options:
            return [], scored
        top = options[0][1]
        total = top + math.log(sum(math.exp(lp - top) for lp in found.values()))
        return [(lp - total, {p: v for (_, p), v in zip(text, values)}) for values, lp in options], scored

    def _search(
        self, equations: Equations, filled: list[int | None], ranked: list[list[Option]]
    ) -> tuple[tuple[float, list[int]] | None, int]:
        tries = 0
        for logprob, options in itertools.islice(_best_first(ranked), self.max_tries):
            tries += 1
            message = list(filled)
            for _, tokens in options:
                for p, t in tokens.items():
                    message[p] = t
            if _fits(equations, message):
                return (logprob, message), tries
        return None, tries

    @staticmethod
    def _results(equations: Equations, message: list[int], clock: float, p: float) -> dict[int, Result]:
        all_ = message + hash_tokens_of(message)
        return {
            d: Result([0 if i is None else all_[i] for i in equations.slots.of[d]], clock, p)
            for d in equations.lost_packets
        }


def _logprob(candidates: Candidates, token: int) -> float:
    """Tokens the model did not list share the probability that is left."""
    if token in candidates:
        return candidates[token]
    left = max(1e-6, 1 - sum(math.exp(lp) for lp in candidates.values()))
    return math.log(left / VOCABULARY)


def _subtract(total: int, parity_no: int, tokens: list[tuple[int, int]]) -> int:
    for d, token in tokens:
        total ^= erasure.times(erasure.rs_factor(parity_no, d), token)
    return total


def _fits(equations: Equations, message: list[int]) -> bool:
    """Does the message's own hash agree with the hash tokens and parity that arrived?"""
    hash_ = hash_tokens_of(message)
    if any(k is not None and k != h for k, h in zip(equations.hash_tokens, hash_)):
        return False
    all_ = message + hash_
    for lost, sums in equations.columns:
        if any(p >= len(message) for _, p in lost):
            for q, total in zip(equations.parities, sums):
                if _subtract(total, q, [(d, all_[p]) for d, p in lost]):
                    return False
    return True


def _best_first(ranked: list[list[Option]]) -> Iterator[tuple[float, list[Option]]]:
    """Combinations of one option per slot, most likely first."""
    start = (0,) * len(ranked)
    heap = [(-sum(options[0][0] for options in ranked), start)]
    seen = {start}
    while heap:
        cost, at = heapq.heappop(heap)
        yield -cost, [options[i] for options, i in zip(ranked, at)]
        for slot, i in enumerate(at):
            if i + 1 < len(ranked[slot]):
                after = at[:slot] + (i + 1,) + at[slot + 1 :]
                if after not in seen:
                    seen.add(after)
                    heapq.heappush(heap, (cost + ranked[slot][i][0] - ranked[slot][i + 1][0], after))


def parity_recovery(lm, name: str = "modernbert-large"):
    """For cart.sim.experiment: one model for both CART and CART + FEC."""
    from ..sim.experiment import Recovery

    return Recovery(name, lambda tokens, seed: ParityRecoverer(lm))
