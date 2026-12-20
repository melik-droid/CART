"""Experiment 4: how much may the model be asked to guess? The basis of HybridFormat.max_guessed.

    python 2_ne_zaman_denenmeli.py lm.sqlite

The solver tries every case here (no limit on share or time, 1000 options per slot). The share is
(lost data packets - parity packets that arrived) / data packets. Tuning data only.
"""
import json
import math
import statistics
import sys
from collections import defaultdict

from cart.baselines.hybrid import HybridFormat
from cart.baselines.methods import fixed_parity, hybrid
from cart.baselines.plain import cart_frames, digest_budget
from cart.baselines.solver import ParityRecoverer
from cart.recovery.dataset import load_messages
from cart.recovery.lm import MaskedLM
from cart.sim.experiment import Channel, Message, Recovery, run

lm = MaskedLM(cache_path=sys.argv[1])
log = defaultdict(list)


class Logged(ParityRecoverer):
    def solve(self, equations, history):
        out = super().solve(equations, history)
        result = next(iter(out.values()))
        share = (len(equations.lost_packets) - len(equations.parities)) / equations.slots.packets
        log[share].append((result.tokens is not None, result.elapsed_ms))
        return out


old = json.load(open("data/deney_2/items.json"))
messages = [Message(f"d2-{i}", x["text"], tuple(x["hist"])) for i, x in enumerate(old)]
messages += load_messages("data/b2/conversations.jsonl", "tune")
methods = [hybrid(n, HybridFormat(b, max_guessed=1.0))
           for n, b in (("a", digest_budget), ("b", fixed_parity(2)), ("c", cart_frames))]
channels = [Channel("a", 0.05), Channel("b", 0.1), Channel("c", 0.1, 3), Channel("d", 0.2)]
recovery = Recovery("real", lambda ids, seed: Logged(lm, max_options=1000, max_ms=math.inf))
for _ in run(methods, messages, channels, lm.tokenizer, recovery):
    pass

print("share to guess   tried  solved  mean ms")
for low, high in ((0, 0.2), (0.2, 0.3), (0.3, 0.4), (0.4, 0.5), (0.5, 1), (0, 0.4), (0.4, 1)):
    rows = [x for share, v in log.items() if low < share <= high for x in v]
    solved = sum(ok for ok, _ in rows)
    print(f"{low:4.2f} < s <= {high:4.2f}  {len(rows):4}  {solved:4} ({solved / len(rows):4.0%})  "
          f"{statistics.fmean(ms for _, ms in rows):5.0f}")
