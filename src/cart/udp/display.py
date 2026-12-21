"""Terminal output of the demo: received text with LM-recovered tokens in green."""
from __future__ import annotations

import os
from collections.abc import Sequence

from ..core.events import Deliver

GREEN = "\033[32m"
RESET = "\033[0m"


def segments(tokenizer, tokens: Sequence[int]) -> list[str]:
    """Text of each token, such that the pieces join to tokenizer.decode(tokens).

    Decoding prefixes keeps characters whose bytes are split over two tokens intact."""
    out: list[str] = []
    done = ""
    for i in range(len(tokens)):
        text = tokenizer.decode(tokens[: i + 1])
        # A half character decodes as U+FFFD until its next token comes; take it back then.
        keep = len(os.path.commonprefix([done, text]))
        extra = len(done) - keep
        j = len(out) - 1
        while extra > 0 and j >= 0:
            take = min(extra, len(out[j]))
            out[j] = out[j][: len(out[j]) - take]
            extra -= take
            j -= 1
        out.append(text[keep:])
        done = text
    return out


def render(tokenizer, tokens: Sequence[int], recovered: set[int], color: bool = True) -> str:
    parts = segments(tokenizer, tokens)
    if not color:
        return "".join(parts)
    return "".join(f"{GREEN}{p}{RESET}" if i in recovered and p else p for i, p in enumerate(parts))


def summary_line(deliver: Deliver, elapsed_ms: float, recovered_blocks: int) -> str:
    s = deliver.stats
    waited = "without waiting" if s.requests == 0 else f"asked again {s.requests} times"
    return (
        f"{elapsed_ms:.0f} ms · recovered by the LM: {recovered_blocks} · "
        f"packets requested again: {s.requested_packets} · {waited}"
    )
