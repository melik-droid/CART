"""Demo data for the figures: CART and the rivals with a FAKE language model. Not a result.

    python -m cart.analysis.demo_data demo.csv [--limit 120]

Messages are the B2 "tune" conversations. Every channel runs at RTT 600 ms; only 10% independent
loss also runs at the other RTTs, to keep the run small. The fake LM recovers each block with
probability 0.97 in 40 ms (the same assumption as Alperen's first comparison in KARARLAR).
"""
from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import replace
from pathlib import Path

from ..baselines.methods import RIVALS
from ..fakes import FakeTokenizer
from ..sim.experiment import CART, SATELLITE, Channel, Message, Record, fake_recovery, run, write_csv

CHANNELS = [
    Channel("none"),
    Channel("iid-0.02", 0.02),
    Channel("iid-0.05", 0.05),
    Channel("iid-0.1", 0.1),
    Channel("burst3-0.1", 0.1, 3),
    Channel("burst6-0.1", 0.1, 6),
]
RTTS = (300.0, 600.0, 900.0)
MAIN_RTT = 600.0
DATA = Path(__file__).resolve().parents[3] / "data" / "b2" / "conversations.jsonl"


def demo_records(
    messages: Sequence[Message], rtts: Iterable[float] = RTTS, channels: Sequence[Channel] = CHANNELS, seeds=(0,)
) -> Iterator[Record]:
    methods = [CART, *RIVALS]
    tokenizer = FakeTokenizer()
    recovery = fake_recovery(0.97, 40)
    for rtt in rtts:
        chans = channels if rtt == MAIN_RTT else [c for c in channels if c.name == "iid-0.1"]
        yield from run(methods, messages, chans, tokenizer, recovery, replace(SATELLITE, rtt_ms=rtt), seeds)


def main(argv: Sequence[str] | None = None) -> None:
    from ..recovery.dataset import load_messages

    p = argparse.ArgumentParser(prog="python -m cart.analysis.demo_data")
    p.add_argument("out_csv")
    p.add_argument("--limit", type=int, default=None, help="use about N tune messages, half from each source")
    a = p.parse_args(argv)
    # Both sources, so the history figure shows camel and iot.
    half = None if a.limit is None else a.limit // 2
    messages = load_messages(DATA, "tune", "camel")[:half] + load_messages(DATA, "tune", "iot")[:half]
    n = write_csv(a.out_csv, demo_records(messages))
    print(f"wrote {n} rows (fake LM) to {a.out_csv}")


if __name__ == "__main__":
    main()
