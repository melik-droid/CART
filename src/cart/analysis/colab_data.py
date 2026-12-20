"""Real-model data for the B7 figures, meant for a GPU (Colab T4). A preliminary result.

    python -m cart.analysis.colab_data out.csv lm.sqlite [--limit N]

B2 "tune" messages only (the "final" split stays untouched). CART, the three CART + FEC methods,
their rivals with the same parity budget and TCP-style full frames, over the loss settings of
the figures; at 10% independent loss also RTT 300 and 900 ms.
"""
from __future__ import annotations

import argparse
import time
from collections.abc import Iterator, Sequence
from dataclasses import replace

from ..baselines.methods import CART_FEC, CART_FEC_2, CART_FEC_EQUAL, RS_2, RS_EQUAL, RS_FULL, TCP_FULL
from ..sim.experiment import CART, SATELLITE, Channel, Message, Record, Recovery, run, write_csv

METHODS = [CART, CART_FEC, CART_FEC_2, CART_FEC_EQUAL, RS_FULL, RS_2, RS_EQUAL, TCP_FULL]
CHANNELS = [
    Channel("none"),
    Channel("iid-0.02", 0.02),
    Channel("iid-0.05", 0.05),
    Channel("iid-0.1", 0.1),
    Channel("iid-0.2", 0.2),
    Channel("burst3-0.1", 0.1, 3),
    Channel("burst6-0.1", 0.1, 6),
]
EXTRA_RTTS = (300.0, 900.0)


def records(messages: Sequence[Message], recovery: Recovery, seeds=(0,)) -> Iterator[Record]:
    from ..recovery.tokenizer import ModernBertTokenizer

    tokenizer = ModernBertTokenizer()
    yield from run(METHODS, messages, CHANNELS, tokenizer, recovery, SATELLITE, seeds)
    iid10 = [c for c in CHANNELS if c.name == "iid-0.1"]
    for rtt in EXTRA_RTTS:
        yield from run(METHODS, messages, iid10, tokenizer, recovery, replace(SATELLITE, rtt_ms=rtt), seeds)


def main(argv: Sequence[str] | None = None) -> None:
    from ..baselines.solver import parity_recovery
    from ..recovery.dataset import load_messages
    from ..recovery.lm import MaskedLM
    from .demo_data import DATA

    p = argparse.ArgumentParser(prog="python -m cart.analysis.colab_data")
    p.add_argument("out_csv")
    p.add_argument("cache")
    p.add_argument("--limit", type=int, default=None, help="use only the first N tune messages")
    a = p.parse_args(argv)
    messages = load_messages(DATA, "tune")[: a.limit]
    lm = MaskedLM(cache_path=a.cache)
    start = time.time()
    n = write_csv(a.out_csv, records(messages, parity_recovery(lm)))
    print(f"wrote {n} rows from {len(messages)} messages in {time.time() - start:.0f} s on {lm.scorer.machine}")


if __name__ == "__main__":
    main()
