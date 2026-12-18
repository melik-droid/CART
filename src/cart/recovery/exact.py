"""Rule-based detection of exact fields: parts of a message the LM must never predict.

Exact: anything with a digit (numbers, dates, times, amounts, versions, phone numbers, IDs),
URLs, e-mail addresses, domain names, file paths, {{placeholders}} and, by default, all-capital
words (also joined by - or _, like TSHIRT-BLK-M). Not exact: names,
JSON keys and punctuation, true/false/null and plain-word values. When in doubt a part is
exact: extra protection only costs efficiency, the digest catches wrong predictions.
"""
from __future__ import annotations

import re

# Repetitions are bounded so a long message (a log, a base64 blob) is scanned in linear time.
_URL = re.compile(r"https?://\S+|www\.\S+")
_EMAIL = re.compile(r"[\w.+-]{1,64}@[\w-]{1,63}\.[\w.-]{1,253}")
_DOMAIN = re.compile(r"\b(?:[\w-]{1,63}\.){1,8}(?:com|org|net|io|ai|dev|edu|gov|co|tr|de|uk)\b")
_PLACEHOLDER = re.compile(r"\$?\{\{[^{}]*\}\}")  # Bitext data stands real values in as {{Order_Number}} etc.
_URL_TRAIL = ".,;:!?)]}\"'"
# JSON structure characters never belong to a chunk, except a comma between digits (1,249.90)
_CHUNK = re.compile(r'(?:[^\s{}\[\],"]|(?<=\d),(?=\d))+')
_STRIP = ".,;:!?()'"
_DIGIT = re.compile(r"\d")
_CAPS = re.compile(r"[A-Z]{2,}(?:[-_][A-Z0-9]+)*")


def _trim(text: str, a: int, b: int, chars: str) -> tuple[int, int]:
    while a < b and text[a] in chars:
        a += 1
    while b > a and text[b - 1] in chars:
        b -= 1
    return a, b


def _is_exact(core: str, caps_exact: bool) -> bool:
    if _DIGIT.search(core):
        return True
    if ("/" in core or "\\" in core) and len(core) > 1:
        return True
    return caps_exact and _CAPS.fullmatch(core) is not None


def find_exact_spans(text: str, caps_exact: bool = True) -> list[tuple[int, int]]:
    """Character ranges [start, end) of exact fields, sorted; overlapping or touching ranges merged."""
    spans = []
    for m in _URL.finditer(text):
        a, b = _trim(text, m.start(), m.end(), _URL_TRAIL)
        spans.append((a, b))
    for m in _EMAIL.finditer(text):
        a, b = _trim(text, m.start(), m.end(), ".")
        spans.append((a, b))
    for rx in (_DOMAIN, _PLACEHOLDER):
        spans += [(m.start(), m.end()) for m in rx.finditer(text)]
    for m in _CHUNK.finditer(text):
        a, b = _trim(text, m.start(), m.end(), _STRIP)
        if a < b and _is_exact(text[a:b], caps_exact):
            spans.append((a, b))
    merged: list[tuple[int, int]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged
