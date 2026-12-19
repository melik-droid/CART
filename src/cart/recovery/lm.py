"""Masked LM predictions for the lost tokens of a message (B4).

predict() masks the missing positions, puts the newest history in front and returns the
top candidates with their log probabilities for every position. Search and digest checks
are B5's job. The measured time is cached with the result, so a repeated input returns the
same candidates and the same time.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from ..interface import Tokenizer


@dataclass(frozen=True)
class Specials:
    """Ids of the model's special tokens."""

    cls: int
    sep: int
    mask: int


def history_ids(history_tokens: Sequence[Sequence[int]], sep: int, budget: int) -> list[int]:
    """Each message's ids followed by sep, oldest first; only the last `budget` ids are kept."""
    if budget <= 0:
        return []
    ids: list[int] = []
    for message in history_tokens:
        ids.extend(message)
        ids.append(sep)
    return ids[-budget:]


def build_input(
    tokens: Sequence[int | None],
    positions: Sequence[int],
    history: Sequence[int],
    specials: Specials,
    max_len: int,
) -> tuple[list[int], list[int]]:
    """[CLS] + history + message + [SEP], with [MASK] at the positions.

    Returns the input ids and, for each position in order, its index in the input.
    History is cut from its oldest end when the whole does not fit in max_len.
    """
    holes = {i for i, t in enumerate(tokens) if t is None}
    if len(set(positions)) != len(positions) or set(positions) != holes:
        raise ValueError("positions must list every None in tokens exactly once")
    room = max_len - 2 - len(tokens)
    if room < 0:
        raise ValueError(f"message of {len(tokens)} tokens does not fit in {max_len}")
    history = list(history)[len(history) - room :] if len(history) > room else list(history)
    offset = 1 + len(history)
    ids = [specials.cls, *history, *(specials.mask if t is None else t for t in tokens), specials.sep]
    return ids, [offset + p for p in positions]


class Scorer(Protocol):
    """Runs the masked LM. Only score() is timed."""

    name: str  # model name, part of the cache key
    specials: Specials
    max_len: int

    def score(self, input_ids: list[int], mask_indices: list[int], top_k: int) -> list[dict[int, float]]:
        """For each mask index, the top_k token ids with their log probabilities."""
        ...


@dataclass(frozen=True)
class Prediction:
    candidates: list[dict[int, float]]  # one per position, in positions order; token id -> log probability
    elapsed_ms: float  # measured when the model first ran on this input


class LMCache:
    """Predictions by input key in SQLite; in memory when no path is given."""

    def __init__(self, path: str | Path | None = None) -> None:
        self._db = sqlite3.connect(":memory:" if path is None else str(path))
        self._db.execute("CREATE TABLE IF NOT EXISTS prediction (key TEXT PRIMARY KEY, value TEXT NOT NULL)")

    def get(self, key: str) -> Prediction | None:
        row = self._db.execute("SELECT value FROM prediction WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        value = json.loads(row[0])
        return Prediction([{t: lp for t, lp in c} for c in value["candidates"]], value["elapsed_ms"])

    def put(self, key: str, value: Prediction) -> None:
        # Pairs, not dicts: JSON would turn the token ids into strings.
        data = {"candidates": [list(c.items()) for c in value.candidates], "elapsed_ms": value.elapsed_ms}
        self._db.execute("INSERT OR REPLACE INTO prediction VALUES (?, ?)", (key, json.dumps(data)))
        self._db.commit()


class MaskedLM:
    """Candidates for the missing tokens of one message, given the conversation's history."""

    def __init__(
        self,
        scorer: Scorer | None = None,
        tokenizer: Tokenizer | None = None,
        cache_path: str | Path | None = None,
        top_k: int = 100,
        history_tokens: int = 250,
        device: str | None = None,
    ) -> None:
        if tokenizer is None:
            from .tokenizer import ModernBertTokenizer

            tokenizer = ModernBertTokenizer()
        if scorer is None:
            scorer = ModernBertScorer(device)
        self.scorer = scorer
        self.tokenizer = tokenizer
        self.top_k = top_k
        self.history_tokens = history_tokens
        self._cache = LMCache(cache_path)

    def predict(self, tokens: Sequence[int | None], positions: Sequence[int], history: Sequence[str]) -> Prediction:
        """tokens: the whole message, None where missing; positions: every None, in the order wanted.

        history: earlier verified messages, oldest first.
        """
        if not positions and None not in tokens:
            return Prediction([], 0.0)
        sp = self.scorer.specials
        past = history_ids(
            [[t for t, _ in self.tokenizer.tokenize_message(m)] for m in history], sp.sep, self.history_tokens
        )
        ids, at = build_input(tokens, positions, past, sp, self.scorer.max_len)
        key = hashlib.sha256(json.dumps([self.scorer.name, self.top_k, ids, at]).encode()).hexdigest()
        found = self._cache.get(key)
        if found is not None:
            return found
        start = time.perf_counter()
        candidates = self.scorer.score(ids, at, self.top_k)
        result = Prediction(candidates, (time.perf_counter() - start) * 1e3)
        self._cache.put(key, result)
        return result
