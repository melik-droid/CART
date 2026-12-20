"""Main experiment, part 1 (DENEY_5): held-out messages, assumed channels, real model.

Run on a GPU (Colab T4) from the repository root:
    python docs/deneyler/deney_5/1_ana_deney.py out.csv lm.sqlite [--limit N] [--seeds 0,1,2]

Messages: B2 "final" conversations and the held-out long messages (data/b2/uzun_final.jsonl).
Methods and channels: cart.analysis.colab_data. Nothing was tuned on these messages.
"""
import argparse
import time

from cart.analysis.colab_data import records
from cart.baselines.solver import parity_recovery
from cart.recovery.dataset import load_messages
from cart.recovery.lm import MaskedLM
from cart.recovery.long_messages import ROOT, load_long
from cart.sim.experiment import write_csv

p = argparse.ArgumentParser()
p.add_argument("out_csv")
p.add_argument("cache")
p.add_argument("--limit", type=int, default=None, help="first N messages of each group (timing runs)")
p.add_argument("--seeds", default="0,1,2")
a = p.parse_args()
short = load_messages(ROOT / "data" / "b2" / "conversations.jsonl", "final")[: a.limit]
long = load_long(ROOT / "data" / "b2" / "uzun_final.jsonl")[: a.limit]
seeds = tuple(int(s) for s in a.seeds.split(","))
lm = MaskedLM(cache_path=a.cache)
start = time.time()
n = write_csv(a.out_csv, records(short + long, parity_recovery(lm), seeds))
print(f"{n} rows, {len(short)} short + {len(long)} long messages, seeds {seeds}, "
      f"{time.time() - start:.0f} s on {lm.scorer.machine}", flush=True)
