"""Measure the exact rules against a hand-labelled set (data/exact_etiketli.jsonl).

Counting is per character. A label is a string that must be exact wherever it stands alone
in the text (not inside a longer word). Labelled characters the rules do not cover are
missed; covered characters that no label asks for are extra.

    python -m cart.recovery.eval_exact data/exact_etiketli.jsonl
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict

from .exact import find_exact_spans


def _runs(text: str, mask: list[bool]) -> list[str]:
    out, start = [], None
    for i, m in enumerate(mask + [False]):
        if m and start is None:
            start = i
        elif not m and start is not None:
            out.append(text[start:i])
            start = None
    return out


def evaluate(rows: list[dict], caps_exact: bool = True) -> dict:
    missed = extra = labeled = 0
    missed_examples, extra_examples = [], []
    for row in rows:
        text = row["text"]
        want = [False] * len(text)
        for label in row["exact"]:
            for m in re.finditer(r"(?<!\w)" + re.escape(label) + r"(?!\w)", text):
                want[m.start():m.end()] = [True] * (m.end() - m.start())
        got = [False] * len(text)
        for a, b in find_exact_spans(text, caps_exact):
            got[a:b] = [True] * (b - a)
        miss = [w and not g for w, g in zip(want, got)]
        more = [g and not w for w, g in zip(want, got)]
        labeled += sum(want)
        missed += sum(miss)
        extra += sum(more)
        missed_examples += [(text, p) for p in _runs(text, miss)]
        extra_examples += [(text, p) for p in _runs(text, more)]
    return dict(labeled_chars=labeled, missed_chars=missed, extra_chars=extra,
                missed_examples=missed_examples, extra_examples=extra_examples)


def main(path: str) -> None:
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    groups = defaultdict(list)
    for row in rows:
        groups[row.get("src", "?")].append(row)
    for name, part in [("ALL", rows)] + sorted(groups.items()):
        r = evaluate(part)
        covered = sum(len(t) for t in (x["text"] for x in part))
        print(f"{name:12s} messages={len(part):3d} labeled={r['labeled_chars']:5d} "
              f"missed={r['missed_chars']:4d} ({r['missed_chars'] / max(1, r['labeled_chars']):.1%}) "
              f"extra={r['extra_chars']:4d} ({r['extra_chars'] / max(1, covered):.1%} of all chars)")
    r = evaluate(rows)
    print("\nmissed:", sorted({p for _, p in r["missed_examples"]}))
    print("extra: ", sorted({p for _, p in r["extra_examples"]}))


if __name__ == "__main__":
    main(sys.argv[1])
