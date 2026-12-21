"""Main experiment, part 2 (DENEY_6): held-out messages, Sionna satellite losses, real model.

Run on a GPU (Colab T4) from the repository root:
    python docs/deneyler/deney_6/1_ana_deney.py out.csv lm.sqlite [--limit N] [--seeds 0,1,2] [--lists a,b]

Same messages, methods and seeds as part 1 (deney_5/1_ana_deney.py); only the channels differ.
LISTS was fixed before any result was seen. --lists runs a part of them, so that several GPUs
of the same kind can share the work. Run nothing else on the machine: the model is timed.
"""
import argparse
import time

from cart.analysis.colab_data import METHODS
from cart.baselines.solver import parity_recovery
from cart.recovery.dataset import load_messages
from cart.recovery.lm import MaskedLM
from cart.recovery.long_messages import ROOT, load_long
from cart.sim.experiment import run, write_csv
from cart.sim.satellite import load_trace

LISTS = (
    *(f"robust_rural_3kmh_{snr:+d}dB" for snr in (-8, -6, -4, -2, 0, 2)),
    *(f"robust_urban-nlos_3kmh_{snr:+d}dB" for snr in (-4, -2, 0, 2, 4, 6)),
    "fast_rural_3kmh_+10dB",
    "fast_rural_50kmh_+10dB",
)


def records(names, messages, lm, seeds):
    recovery = parity_recovery(lm)
    for name in names:
        start = time.time()
        channel, link = load_trace(ROOT / "data" / "sionna" / f"{name}.txt")
        yield from run(METHODS, messages, [channel], lm.tokenizer, recovery, link, seeds)
        print(f"{name}: {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out_csv")
    p.add_argument("cache")
    p.add_argument("--limit", type=int, default=None, help="first N messages of each group (timing runs)")
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--lists", default=",".join(LISTS))
    a = p.parse_args()
    names = a.lists.split(",")
    if unknown := set(names) - set(LISTS):
        p.error(f"not in LISTS: {sorted(unknown)}")
    short = load_messages(ROOT / "data" / "b2" / "conversations.jsonl", "final")[: a.limit]
    long = load_long(ROOT / "data" / "b2" / "uzun_final.jsonl")[: a.limit]
    seeds = tuple(int(s) for s in a.seeds.split(","))
    lm = MaskedLM(cache_path=a.cache)
    start = time.time()
    n = write_csv(a.out_csv, records(names, short + long, lm, seeds))
    print(f"{n} rows, {len(names)} lists, {len(short)} short + {len(long)} long messages, seeds {seeds}, "
          f"{time.time() - start:.0f} s on {lm.scorer.machine}", flush=True)
