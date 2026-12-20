"""Deney 7: first look at the methods on Sionna losses, long messages, real model.

    python 3_yontemler.py lm.sqlite

Run it alone: the time of the model is measured.
"""
import json
import random
import statistics
import sys
from pathlib import Path

from cart.baselines.methods import CART_FEC, CART_FEC_2, RS_2, RS_FULL, TCP_FULL
from cart.baselines.solver import parity_recovery
from cart.recovery.lm import MaskedLM
from cart.sim.experiment import CART, Message, run, summary
from cart.sim.satellite import load_trace

ROOT = Path(__file__).parents[3]
LISTS = ("robust_rural_3kmh_-4dB", "robust_rural_3kmh_-2dB", "robust_urban-nlos_3kmh_+0dB",
         "fast_rural_3kmh_+10dB", "fast_rural_50kmh_+10dB")

lm = MaskedLM(cache_path=sys.argv[1])
recovery = parity_recovery(lm)
items = json.load(open(ROOT / "data" / "deney_2" / "items.json"))
messages = [Message(f"d2-{i}", x["text"], tuple(x["hist"]), "deney2") for i, x in enumerate(items)]


def compare(name, a, b):
    d = [x.time_ms - y.time_ms for x, y in zip(a, b) if x.delivered and y.delivered]
    rng = random.Random(0)
    m = sorted(statistics.fmean(rng.choices(d, k=len(d))) for _ in range(2000))
    print(f"  {name}: {statistics.fmean(d):+.0f} [{m[50]:+.0f}, {m[1949]:+.0f}] ms", flush=True)


for name in LISTS:
    channel, link = load_trace(ROOT / "data" / "sionna" / f"{name}.txt")
    print(f"\n## {name}, loss {channel.loss_rate:.1%}")
    by = {}
    for method in (CART, TCP_FULL, RS_FULL, CART_FEC, RS_2, CART_FEC_2):
        rows = by[method.name] = list(run([method], messages, [channel], lm.tokenizer, recovery, link))
        s = summary(rows)[0]
        print(f"{method.name:11} mean={s['mean_ms']:5.0f} p50={s['p50_ms']:5.0f} p95={s['p95_ms']:5.0f} "
              f"waited={s['waited']:6.1%} frames={s['frames']:5.1f} undelivered={s['undelivered']}", flush=True)
    compare("cart-fec - rs-full", by["cart-fec"], by["rs-full"])
    compare("cart-fec-2 - rs-2", by["cart-fec-2"], by["rs-2"])
    compare("cart-fec - cart", by["cart-fec"], by["cart"])
