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
    machine: str  # where the time is measured (GPU name, "mps" or "cpu"); stored with each result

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
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS prediction (key TEXT PRIMARY KEY, value TEXT NOT NULL, machine TEXT NOT NULL)"
        )

    def get(self, key: str) -> Prediction | None:
        row = self._db.execute("SELECT value FROM prediction WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        value = json.loads(row[0])
        return Prediction([{t: lp for t, lp in c} for c in value["candidates"]], value["elapsed_ms"])

    def put(self, key: str, value: Prediction, machine: str) -> None:
        # Pairs, not dicts: JSON would turn the token ids into strings.
        data = {"candidates": [list(c.items()) for c in value.candidates], "elapsed_ms": value.elapsed_ms}
        self._db.execute("INSERT OR REPLACE INTO prediction VALUES (?, ?, ?)", (key, json.dumps(data), machine))
        self._db.commit()

    def machines(self) -> dict[str, int]:
        """Stored results per machine: times from different machines should not be mixed in one report."""
        return dict(self._db.execute("SELECT machine, COUNT(*) FROM prediction GROUP BY machine").fetchall())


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
        self._cache.put(key, result, self.scorer.machine)
        return result

    def cache_machines(self) -> dict[str, int]:
        """Cached results per machine that measured them."""
        return self._cache.machines()


class ModernBertScorer:
    """ModernBERT large on CUDA (fp16), else MPS, else CPU (fp32)."""

    max_len = 8192

    def __init__(self, device: str | None = None) -> None:
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer

        from .tokenizer import MODEL_NAME

        if device is None:
            device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
        self._torch = torch
        self.device = device
        self.machine = torch.cuda.get_device_name(0) if device == "cuda" else device
        self.name = MODEL_NAME
        tok = AutoTokenizer.from_pretrained(MODEL_NAME)
        dtype = torch.float16 if device == "cuda" else torch.float32
        self._model = AutoModelForMaskedLM.from_pretrained(MODEL_NAME, dtype=dtype).to(device).eval()
        self.specials = Specials(tok.cls_token_id, tok.sep_token_id, tok.mask_token_id)
        # Candidates: printable, non-special tokens only (same filter as experiment 3).
        special = set(tok.all_special_ids)
        names = tok.convert_ids_to_tokens(list(range(len(tok))))
        allowed = [
            i
            for i, t in enumerate(names)
            if t is not None and i not in special and not t.startswith(("[unused", "<|", "|||"))
        ]
        vocab = self._model.config.vocab_size
        allowed_set = set(allowed)
        self.banned_ids = [i for i in range(vocab) if i not in allowed_set]
        bias = torch.full((vocab,), float("-inf"))
        bias[allowed] = 0.0
        self._bias = bias.to(device)
        self.score([self.specials.cls, self.specials.mask, self.specials.sep], [1], 1)  # warm-up, not timed

    def _sync(self) -> None:
        if self.device == "cuda":
            self._torch.cuda.synchronize()
        elif self.device == "mps":
            self._torch.mps.synchronize()

    def score(self, input_ids: list[int], mask_indices: list[int], top_k: int) -> list[dict[int, float]]:
        torch = self._torch
        with torch.no_grad():
            x = torch.tensor([input_ids], device=self.device)
            logits = self._model(input_ids=x, attention_mask=torch.ones_like(x)).logits[0]
            rows = logits[torch.tensor(mask_indices, device=self.device)].float()
            values, ids = (torch.log_softmax(rows, -1) + self._bias).topk(top_k, -1)
            self._sync()
        return [dict(zip(i, v)) for i, v in zip(ids.tolist(), values.tolist())]
