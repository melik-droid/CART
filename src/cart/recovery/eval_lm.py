"""Repeat experiment 3 (8-token blocks, 250 tokens of history) with MaskedLM: B4 is done when
the rates match. Same data, packets and loss draws as docs/deneyler/deney_3/1_paket_boyu_ve_gecmis.py;
only the model call and the history (whole messages instead of word by word) differ.

Run on a GPU: python -m cart.recovery.eval_lm items.json lm.sqlite
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
import time
import zlib

INF = float("inf")
CAP = 3000
SIZE = 8  # tokens per block
HISTORY = 250


def rank(cands: list[dict[int, float]], truth: list[int], bin: float = 0.02) -> float:
    """Number of candidate combinations at least as likely as the true one (inf if truth not listed)."""
    tot = 0.0
    ds = []
    for c, t in zip(cands, truth):
        lp = c.get(t)
        if lp is None:
            return INF
        top = max(c.values())
        tot += top - lp
        ds.append([int((top - v) / bin) for v in c.values()])
    size = int(tot / bin) + 2
    cnt = [0.0] * size  # cnt[b]: combinations whose distance from the best is in bin b
    cnt[0] = 1.0
    for d in ds:
        new = [0.0] * size
        for b in d:
            if b < size:
                for k in range(size - b):
                    new[k + b] += cnt[k]
        cnt = new
    # the experiment's numpy version keeps bins 0..int(tot/bin)+1 and sums them all
    return sum(cnt)


def wide(n: int) -> list[int]:
    """Experiment 3's send order: step coprime with n keeping 1..4 consecutive sends far apart."""
    if n <= 2:
        return list(range(n))

    def c(a: int) -> int:
        return min(a % n, -a % n)

    s = max(
        (s for s in range(1, n) if math.gcd(s, n) == 1),
        key=lambda s: (min(c(s * k) for k in (1, 2, 3, 4) if k < n), c(s)),
    )
    return [(i * s) % n for i in range(n)]


def packets(free: list[int], size: int) -> list[list[int]]:
    """Token interleaving: packet i holds tokens i, i+n, ...; returned in send order."""
    n = math.ceil(len(free) / size)
    blocks = [free[i::n] for i in range(n)]
    return [blocks[j] for j in wide(n)]


def lost_positions(kind: str, count: int, n: int, r: random.Random) -> list[int]:
    if kind == "single":
        return [r.randrange(n)]
    start = r.randrange(n - count + 1)
    return list(range(start, start + count))


def main(items_path: str, cache_path: str) -> None:
    from .lm import MaskedLM
    from .tokenizer import ModernBertTokenizer

    items = json.load(open(items_path))
    tok = ModernBertTokenizer()
    lm = MaskedLM(tokenizer=tok, cache_path=cache_path, history_tokens=HISTORY)
    print("device", lm.scorer.device, "items", len(items), flush=True)
    prepared = []
    for x in items:
        ids, own = [], []
        for i, w in enumerate(x["words"]):
            t = [t for t, _ in tok.tokenize_message(" " + w)]
            own += [i] * len(t)
            ids += t
        free = [p for p, o in enumerate(own) if not x["exact"][o]]
        prepared.append((ids, free, x["hist"]))

    t0 = time.time()
    for kind, count in (("single", 1), ("burst", 3)):
        r = random.Random(zlib.crc32(f"S{SIZE}|H{HISTORY}|{kind}{count}".encode()))
        hits = blocks = 0
        all_ok = []
        ms = []
        for ids, free, hist in prepared:
            P = packets(free, SIZE)
            if kind == "burst" and len(P) < count:
                continue
            pk = [P[j] for j in lost_positions(kind, count, len(P), r)]
            left = list(range(len(pk)))
            first = None
            for passes in range(1, 5):
                gap = sorted(q for a in left for q in pk[a])
                gs = set(gap)
                pred = lm.predict([None if q in gs else t for q, t in enumerate(ids)], gap, hist)
                at = {q: i for i, q in enumerate(gap)}
                rk = {a: rank([pred.candidates[at[q]] for q in pk[a]], [ids[q] for q in pk[a]]) for a in left}
                if first is None:
                    first = rk
                    ms.append(pred.elapsed_ms)
                new = [a for a in left if rk[a] > CAP]
                stuck = len(new) == len(left)
                left = new
                if stuck or not left:
                    break
            hits += sum(v <= CAP for v in first.values())
            blocks += len(pk)
            all_ok.append(not left)
        print(
            f"{kind}{count}: blocks={blocks} p3000={hits / blocks:.3f} "
            f"all recovered={statistics.mean(all_ok):.3f} LM median {statistics.median(ms):.1f} ms",
            flush=True,
        )
    print("cached results per machine:", lm.cache_machines(), flush=True)
    print(f"DONE {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
