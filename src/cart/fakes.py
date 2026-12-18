"""Stand-ins for B's tokenizer and recoverer, so role A can build and test without the LM.

Not for results: the real implementations go in cart.recovery.
"""
from __future__ import annotations

import random
import re
import unicodedata
from collections.abc import Sequence

from .interface import Result

_PIECE = re.compile(r"\s*\S+|\s+")  # a word with its leading whitespace, or trailing whitespace


class FakeTokenizer:
    """One token per word, ids handed out in order of first appearance.

    A word containing a digit counts as exact. Round-trips exactly, like the real one.
    """

    def __init__(self) -> None:
        self._ids: dict[str, int] = {}
        self._pieces: list[str] = []

    def tokenize_message(self, message: str) -> list[tuple[int, bool]]:
        out = []
        for piece in _PIECE.findall(unicodedata.normalize("NFC", message)):
            if piece not in self._ids:
                self._ids[piece] = len(self._pieces)
                self._pieces.append(piece)
            out.append((self._ids[piece], any(c.isdigit() for c in piece)))
        return out

    def decode(self, token_ids: Sequence[int]) -> str:
        return "".join(self._pieces[t] for t in token_ids)


class FakeRecoverer:
    """Recovers each lost packet with a fixed probability, using the original tokens.

    The simulation registers every sent message with `register`. On `recover`, the
    message is found by its received tokens. Like the real recoverer, it never returns
    wrong tokens and gives up on packets whose digest is missing.
    """

    def __init__(self, success_rate: float, elapsed_ms: float = 30.0, seed: int = 0) -> None:
        self.success_rate = success_rate
        self.elapsed_ms = elapsed_ms
        self._rng = random.Random(seed)
        self._messages: list[list[int]] = []

    def register(self, tokens: Sequence[int]) -> None:
        self._messages.append(list(tokens))

    def _original(self, tokens: Sequence[int | None]) -> list[int]:
        for m in reversed(self._messages):
            if len(m) == len(tokens) and all(t is None or t == o for t, o in zip(tokens, m)):
                return m
        raise KeyError("message was not registered with FakeRecoverer")

    def recover(
        self,
        tokens: Sequence[int | None],
        missing: dict[int, list[int]],
        history: Sequence[str],
        digests: dict[int, bytes],
    ) -> dict[int, Result]:
        original = self._original(tokens)
        out = {}
        for packet_no, positions in missing.items():
            ok = packet_no in digests and self._rng.random() < self.success_rate
            found = [original[p] for p in positions] if ok else None
            out[packet_no] = Result(found, self.elapsed_ms, 1.0 if ok else 0.0)
        return out
