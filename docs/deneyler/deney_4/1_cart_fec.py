"""Experiment 4: CART + FEC against its parts, end to end with the real model.

    python 1_cart_fec.py lm.sqlite rows.csv.gz

Run from the repository root, with ".[lm]" installed. Model results and their measured times are
kept in lm.sqlite, so a second run gives the same numbers. Uses tuning data only.
"""
import gzip
import json
import random
import statistics
import sys
import time
from dataclasses import astuple, fields

from cart.baselines.methods import (
    CART_FEC, CART_FEC_2, CART_FEC_EQUAL, RS_2, RS_EQUAL, RS_FULL, TCP_FULL,
)
from cart.baselines.solver import parity_recovery
from cart.recovery.dataset import load_messages
from cart.recovery.lm import MaskedLM
from cart.sim.experiment import CART, Channel, Message, Record, run, summary

CHANNELS = [Channel("iid-0.02", 0.02), Channel("iid-0.05", 0.05), Channel("iid-0.1", 0.1),
            Channel("iid-0.2", 0.2), Channel("burst3-0.1", 0.1, 3)]
PAIRS = [("cart-fec", "rs-full"), ("cart-fec-2", "rs-2"), ("cart-fec-equal", "rs-equal")]


def interval(differences: list[float]) -> str:
    """Mean and 95% bootstrap interval of paired differences."""
    rng, n = random.Random(0), len(differences)
    means = sorted(statistics.fmean(rng.choices(differences, k=n)) for _ in range(2000))
    return f"{statistics.fmean(differences):+6.1f} [{means[50]:+.1f}, {means[1949]:+.1f}]"


def report(title: str, records: list[Record]) -> None:
    print(f"\n## {title}")
    by: dict[str, list[Record]] = {}
    for r in records:
        by.setdefault(r.method, []).append(r)
    for name, rows in by.items():
        s, tried = summary(rows)[0], [r for r in rows if r.recover_calls]
        print(f"{name:15} n={len(rows)} mean={s['mean_ms']:4.0f} p95={s['p95_ms']:4.0f} waited={s['waited']:.3f} "
              f"frames={s['frames']:5.2f} bytes={s['bytes']:4.0f} undelivered={s['undelivered']} "
              f"tried={len(tried)} solved={sum(not r.waited for r in tried)} "
              f"hash_failures={sum(r.hash_failures for r in rows)}")
    for a, b in PAIRS:
        if a in by and b in by:
            d = [x.time_ms - y.time_ms for x, y in zip(by[a], by[b]) if x.delivered and y.delivered]
            print(f"  {a} - {b}: {interval(d)} ms")
    sys.stdout.flush()


def main(cache: str, out: str) -> None:
    lm = MaskedLM(cache_path=cache)
    recovery = parity_recovery(lm)
    old = json.load(open("data/deney_2/items.json"))
    b2 = load_messages("data/b2/conversations.jsonl", "tune")
    sets = {
        "long messages (experiment 2)": [Message(f"d2-{i}", x["text"], tuple(x["hist"]), "deney2") for i, x in enumerate(old)],
        "B2 camel": [m for m in b2 if m.source == "camel"],
        "B2 iot": [m for m in b2 if m.source == "iot"],
    }
    methods = [CART, TCP_FULL, RS_FULL, CART_FEC, RS_2, CART_FEC_2, RS_EQUAL, CART_FEC_EQUAL]
    everything, start = [], time.time()
    for name, messages in sets.items():
        for channel in CHANNELS:
            records = list(run(methods, messages, [channel], lm.tokenizer, recovery))
            everything += records
            report(f"{name}, {channel.name}", records)
    first = [m for m in b2 if len(m.history) < 3]
    for channel in CHANNELS[2:]:
        records = list(run([CART, RS_FULL, CART_FEC], first, [channel], lm.tokenizer, recovery, seeds=range(1, 11)))
        everything += records
        report(f"first 3 messages of B2 conversations, 10 seeds, {channel.name}", records)
    with gzip.open(out, "wt") as f:
        print(*(x.name for x in fields(Record)), sep=",", file=f)
        for r in everything:
            print(*astuple(r), sep=",", file=f)
    print("\nmodel runs per machine:", lm.cache_machines(), file=sys.stdout)
    print(f"{time.time() - start:.0f} s", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:3])
