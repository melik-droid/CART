"""Experiment 4: one recovered message in full, for the talk.

    python 4_ornek.py lm.sqlite

Messages of 4 data packets and 1 parity packet. Two data packets are lost, so half of the text is
missing; the parity packet arrives. Prints how many messages are solved, and message d2-42.
"""
import json
import random
import sys

from cart.baselines.hybrid import HybridFormat
from cart.baselines.methods import fixed_parity
from cart.baselines.solver import ParityRecoverer
from cart.core.packet import decode
from cart.recovery.lm import MaskedLM

lm = MaskedLM(cache_path=sys.argv[1])
tok = lm.tokenizer
format_ = HybridFormat(fixed_parity(1))
cases = solved = 0
for i, x in enumerate(json.load(open("data/deney_2/items.json"))):
    tokens = tok.tokenize_message(x["text"])
    packets = format_.packetize(0, tokens)
    lost = random.Random(f"d2-{i}/2").sample(range(len(packets)), 2)  # as in 3_kayip_sayisi.py
    if len(packets) != 5 or 4 in lost:
        continue
    here = [decode(p) for j, p in enumerate(packets) if j not in lost]
    parts = format_.reassembly(here[0])
    for p in here[1:]:
        parts.add(p)
    e = parts.equations()
    results = ParityRecoverer(lm).solve(e, x["hist"])
    cases += 1
    solved += all(r.tokens for r in results.values())
    if i == 42:
        gaps = [j for j, t in enumerate(e.tokens) if t is None]
        guesses = [max(c, key=c.get) for c in lm.predict(e.tokens, gaps, x["hist"]).candidates]
        wrong = [(j, g) for j, g in zip(gaps, guesses) if g != tokens[j][0]]
        print("sent:    ", x["text"])
        print("received:", "".join(" ___" if t is None else tok.decode([t]) for t in e.tokens))
        print(f"tokens {len(tokens)}, missing {len(gaps)}, first guess right {len(gaps) - len(wrong)}")
        for j, g in wrong:
            print(f"  first guess {tok.decode([g])!r}, with the parity {tok.decode([tokens[j][0]])!r}")
        print(f"time {next(iter(results.values())).elapsed_ms:.0f} ms")
print(f"all such messages: {solved} of {cases} solved")
