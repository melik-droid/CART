"""Experiment 4: long messages at very high loss. Does the first CART alone overtake FEC?

    python 5_yuksek_kayip.py lm.sqlite
"""
import json
import random
import statistics
import sys

from cart.baselines.methods import CART_FEC, RS_EQUAL, RS_FULL, XOR_SMALL
from cart.baselines.solver import parity_recovery
from cart.recovery.lm import MaskedLM
from cart.sim.experiment import CART, Channel, Message, run, summary

lm = MaskedLM(cache_path=sys.argv[1])
recovery = parity_recovery(lm)
old = json.load(open("data/deney_2/items.json"))
messages = [Message(f"d2-{i}", x["text"], tuple(x["hist"]), "deney2") for i, x in enumerate(old)]
channels = [Channel("iid-0.2", 0.2), Channel("iid-0.3", 0.3), Channel("iid-0.4", 0.4),
            Channel("burst3-0.2", 0.2, 3), Channel("burst3-0.3", 0.3, 3)]
for channel in channels:
    print(f"\n## {channel.name}")
    by = {}
    for method in (CART, XOR_SMALL, RS_FULL, RS_EQUAL, CART_FEC):
        rows = by[method.name] = list(run([method], messages, [channel], lm.tokenizer, recovery))
        s = summary(rows)[0]
        print(f"{method.name:10} mean={s['mean_ms']:5.0f} p50={s['p50_ms']:5.0f} p95={s['p95_ms']:5.0f} waited={s['waited']:6.1%} "
              f"frames={s['frames']:5.1f} bytes={s['bytes']:5.0f} undelivered={s['undelivered']}", flush=True)
    d = [a.time_ms - b.time_ms for a, b in zip(by["cart"], by["rs-full"]) if a.delivered and b.delivered]
    rng = random.Random(0)
    m = sorted(statistics.fmean(rng.choices(d, k=len(d))) for _ in range(2000))
    print(f"  cart - rs-full: {statistics.fmean(d):+.0f} [{m[50]:+.0f}, {m[1949]:+.0f}] ms", flush=True)
