"""B5 measurements on a GPU: recover() on the real packet layout, and false accepts.

1. Messages of experiment 2 are split with the B3 tokenizer and laid out like the sender does
   (3 blocks of 8 tokens per packet). One or two text packets are lost; blocks whose digest was
   in a lost packet too are counted apart.
2. The same losses with the digest cut to 1 and 2 bytes. In the first pass the model sees the
   same input whatever the digest size, so the wrong combinations ranked above the truth are
   known from the 4-byte run. The first-pass false accepts are compared with the count
   expected from those. (Counting the tries of the cut run itself would underestimate: a
   search stops at its first false accept.)

Run: python -m cart.recovery.eval_recover items.json lm.sqlite
"""
from __future__ import annotations

import json
import math
import random
import statistics
import sys
import time
import zlib
from collections.abc import Sequence

from ..core.packetizer import Layout, PacketConfig
from ..interface import packet_digest
from .recoverer import LMRecoverer, search


def lost_blocks(layout: Layout, lost_packets: list[int]) -> tuple[list[int], set[int]]:
    """Blocks of the lost text packets, sorted; and those whose digest was in a lost packet too."""
    blocks = sorted(b for p in lost_packets for b in layout.packets[p])
    carried = {b for p in lost_packets for b in layout.digests_in(p)}
    return blocks, set(blocks) & carried


def expected_false_accepts(wrong_tries: Sequence[int], digest_bytes: int) -> float:
    """Expected number of searches that accept a wrong combination, given wrong tries per search."""
    p = 2.0 ** (-8 * digest_bytes)
    return sum(1 - (1 - p) ** n for n in wrong_tries)


def measure_try_ms(n: int = 30000) -> float:
    """Cost of one try in a failing search with 8 positions of 100 candidates, in ms."""
    cands = [{i: -i * 0.01 for i in range(100)} for _ in range(8)]
    runs = max(1, n // 3000)
    start = time.perf_counter()
    for _ in range(runs):
        search(cands, 0, b"\xff\xff\xff\xff", 3000)
    return (time.perf_counter() - start) * 1e3 / (runs * 3000)


def main(items_path: str, cache_path: str) -> None:
    from .lm import MaskedLM
    from .tokenizer import ModernBertTokenizer

    print(f"try_ms {measure_try_ms():.5f}", flush=True)
    items = json.load(open(items_path))
    tok = ModernBertTokenizer()
    lm = MaskedLM(tokenizer=tok, cache_path=cache_path)
    print("device", lm.scorer.machine, "items", len(items), flush=True)
    config = PacketConfig()
    t0 = time.time()
    for k in (1, 2):
        r = random.Random(zlib.crc32(f"B5|{k}".encode()))
        cases = []
        for x in items:
            pairs = tok.tokenize_message(x["text"])
            places = [i for i, (_, exact) in enumerate(pairs) if not exact]
            if not places:
                continue
            layout = Layout(len(places), config)
            if len(layout.packets) < k:
                continue
            lost = r.sample(range(len(layout.packets)), k)
            blocks, no_digest = lost_blocks(layout, lost)
            truth = [t for t, _ in pairs]
            missing = {b: [places[i] for i in layout.tokens_of(b)] for b in blocks}
            cases.append((truth, missing, no_digest, x["hist"]))
        exposure: dict[tuple[int, int], int] = {}  # (case, block) -> wrong tries before the truth, 4-byte run
        for digest_bytes in (4, 2, 1):
            rec = LMRecoverer(lm, digest_bytes=digest_bytes)
            searchable = recovered = no_dig = wrong = 0
            whole, elapsed = [], []
            first_wrong = 0
            first_exposure = []
            for case, (truth, missing, no_digest, hist) in enumerate(cases):
                gone = {p for ps in missing.values() for p in ps}
                tokens = [None if i in gone else t for i, t in enumerate(truth)]
                digests = {
                    b: packet_digest(b, [truth[p] for p in ps]) for b, ps in missing.items() if b not in no_digest
                }
                out = rec.recover(tokens, missing, hist, digests)
                no_dig += len(no_digest)
                searchable += len(digests)
                ok = True
                for b, res in out.items():
                    real = [truth[p] for p in missing[b]]
                    if res.tokens is None:
                        ok = False
                    elif res.tokens == real:
                        recovered += 1
                    else:
                        wrong += 1
                        ok = False
                    passes = rec.last.get(b, [])
                    if not passes:
                        continue
                    f = passes[0]
                    if digest_bytes == 4:
                        exposure[case, b] = f.tries - (1 if f.tokens == real else 0)
                    else:
                        first_exposure.append(exposure[case, b])
                        first_wrong += f.tokens is not None and f.tokens != real
                whole.append(ok)
                elapsed.append(max((res.elapsed_ms for res in out.values()), default=0.0))
            exp = expected_false_accepts(first_exposure, digest_bytes)
            print(
                f"k={k} packets lost, digest {digest_bytes} B: messages={len(cases)} "
                f"blocks searchable={searchable} recovered={recovered / max(1, searchable):.3f} "
                f"digest lost too={no_dig / max(1, no_dig + searchable):.3f} "
                f"all recovered={statistics.mean(whole):.3f} "
                f"elapsed median={statistics.median(elapsed):.1f} max={max(elapsed):.1f} ms | "
                f"false accepts (final) {wrong} | first pass measured={first_wrong} "
                f"expected={exp:.2f} (sd {math.sqrt(exp):.2f})",
                flush=True,
            )
    print("cached results per machine:", lm.cache_machines(), flush=True)
    print(f"DONE {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
