"""Masked LM predictions for the lost tokens of a message (B4).

predict() masks the missing positions, puts the newest history in front and returns the
top candidates with their log probabilities for every position. Search and digest checks
are B5's job. The measured time is cached with the result, so a repeated input returns the
same candidates and the same time.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass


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
