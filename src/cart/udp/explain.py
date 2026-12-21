"""What the step-by-step view shows about one message: its layout, and how recovery found the text.

Only watches the protocol. TracingRecoverer gives the same results as ParityRecoverer and keeps
the numbers it came across; they become JSON once the true text is known.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from ..baselines import erasure
from ..baselines.hybrid import HybridFormat, Slots, hash_tokens_of
from ..baselines.solver import ParityRecoverer
from .display import segments


def layout_view(tokenizer, text: str, format_: HybridFormat) -> dict:
    """Pieces of the text and the positions in every data packet, slot by slot.

    Positions from len(pieces) on are the four parts of the message hash; None is padding."""
    tokens = tokenizer.tokenize_message(text)
    ids = [t for t, _ in tokens]
    slots = Slots(len(ids), format_.packet_tokens)
    return {
        "pieces": segments(tokenizer, ids),
        "packets": slots.of,
        "parity": format_.parity(tokens, slots.packets, format_.frame_bytes),
        "hash": [f"{t:04x}" for t in hash_tokens_of(ids)],
    }


class TracingRecoverer(ParityRecoverer):
    """passes: per run of the model, its candidates, the equations that were open, and the search."""

    def __init__(self, lm, **kwargs) -> None:
        super().__init__(lm, **kwargs)
        self.passes: list[dict] = []

    def solve(self, equations, history):
        self.passes = []
        return super().solve(equations, history)

    def _options(self, lost, sums, parities, candidates):
        options, scored = super()._options(lost, sums, parities, candidates)
        if not self.passes or self.passes[-1]["candidates"] is not candidates:
            self.passes.append({"candidates": candidates, "slots": [], "tries": 0, "found": False})
        self.passes[-1]["slots"].append({"lost": lost, "sums": sums, "parities": parities, "options": options})
        return options, scored

    def _search(self, equations, filled, ranked):
        found, tries = super()._search(equations, filled, ranked)
        self.passes[-1].update(tries=tries, found=found is not None)
        return found, tries


def _text_positions(slot: dict, candidates: dict) -> list[int]:
    return [p for _, p in slot["lost"] if p in candidates]


def _rank(candidates: dict[int, float], token: int) -> int | None:
    """1 for the model's first guess; None if the token is not among its candidates."""
    if token not in candidates:
        return None
    return 1 + sum(lp > candidates[token] for lp in candidates.values())


def forced(slot: dict, known: tuple[int, int], other: int) -> int:
    """The token that the slot's first equation leaves for data packet `other`, once the token
    of the packet known[0] is taken to be known[1]."""
    q = slot["parities"][0]
    rest = slot["sums"][0] ^ erasure.times(erasure.rs_factor(q, known[0]), known[1])
    return erasure.times(erasure.inverse_matrix([[erasure.rs_factor(q, other)]])[0][0], rest)


def _pair_view(tokenizer, passes: list[dict], truth: Sequence[int], vocabulary: int) -> dict | None:
    """The equation that shows best how one good guess gives a token the model did not expect."""
    best = None
    for number, p in enumerate(passes):
        for slot in p["slots"]:
            cands, places = p["candidates"], _text_positions(slot, p["candidates"])
            if len(places) != 2 or len(slot["lost"]) != 2 or len(slot["sums"]) != 1 or not slot["options"]:
                continue
            if any(slot["options"][0][1][x] != truth[x] for x in places):
                continue
            ranks = {x: _rank(cands[x], truth[x]) for x in places}
            easy, hard = sorted(places, key=lambda x: ranks[x] or 1000)
            words = [tokenizer.decode([truth[x]]) for x in (easy, hard)]
            whole = sum(w[0] == " " and w[1:].isalpha() for w in words)  # easier to read than fragments
            # Best of all: part of a code, which no context gives away, next to an ordinary word.
            code = any(c.isdigit() for c in words[1]) and words[0].strip().isalpha()
            score = (code, whole, words[1].strip().isalpha(), ranks[easy] == 1, min(ranks[hard] or 101, 101), -number)
            if (ranks[hard] or 101) > 1 and (best is None or score > best[0]):
                best = (score, number, slot, easy, hard, ranks)
    if best is None:
        return None
    _, number, slot, easy, hard, ranks = best
    packet = {p: d for d, p in slot["lost"]}
    cands = passes[number]["candidates"]
    likely = {tuple(o[x] for x in (easy, hard)): math.exp(lp) for lp, o in slot["options"]}

    def row(a: int, b: int) -> dict:
        real = max(a, b) < vocabulary
        return {
            "easy": tokenizer.decode([a]) if a < vocabulary else None,
            "hard": tokenizer.decode([b]) if b < vocabulary else None,
            "p": likely.get((a, b), 0.0) if real else 0.0,
            "right": (a, b) == (truth[easy], truth[hard]),
        }

    rows = [row(truth[easy], truth[hard])]
    top = max(cands[hard], key=cands[hard].get)  # what the model would have said on its own
    rows.append({**row(forced(slot, (packet[hard], top), packet[easy]), top), "first": True})
    for token in sorted(cands[easy], key=cands[easy].get, reverse=True)[:4]:
        if token != truth[easy] and len(rows) < 4:
            rows.append(row(token, forced(slot, (packet[easy], token), packet[hard])))
    return {
        "easy": easy, "hard": hard, "easy_rank": ranks[easy], "hard_rank": ranks[hard],
        "candidates": len(cands[hard]), "options": len(slot["options"]), "run": number + 1, "rows": rows,
    }


def recover_view(tokenizer, recoverer: TracingRecoverer, truth: Sequence[int], ok: bool, ms: float) -> dict:
    """truth: the tokens of the message as delivered, by recovery or after asking again."""
    passes = recoverer if isinstance(recoverer, list) else recoverer.passes
    runs = []
    for i, p in enumerate(passes):
        open_ = [_text_positions(s, p["candidates"]) for s in p["slots"]]
        still = {x for s in passes[i + 1]["slots"] for x in _text_positions(s, passes[i + 1]["candidates"])} \
            if i + 1 < len(passes) else {x for s in open_ for x in s}
        runs.append({
            "equations": len(p["slots"]), "tries": p["tries"], "found": p["found"],
            "open": sorted(x for s in open_ for x in s),
            "filled": sorted(x for s in open_ for x in s if x not in still),
        })
    guesses = {}
    if passes:
        for position, cands in passes[0]["candidates"].items():
            top = max(cands, key=cands.get)
            guesses[str(position)] = [tokenizer.decode([top]), round(math.exp(cands[top]), 4), top == truth[position]]
    return {"ok": ok, "ms": ms, "guesses": guesses, "runs": runs,
            "pair": _pair_view(tokenizer, passes, truth, 50_368) if passes else None}


def safe(view, *args, **kwargs) -> dict | None:
    """For the browser only: an error in a view must never stop the protocol."""
    try:
        return view(*args, **kwargs)
    except Exception:  # noqa: BLE001 - the view is optional
        return None
