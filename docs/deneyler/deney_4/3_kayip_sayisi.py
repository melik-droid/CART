"""Experiment 4: what happens when exactly 1, 2 or 3 packets of a message are lost?

    python 3_kayip_sayisi.py lm.sqlite

Part 1 drops that many random packets of the first transmission, nothing else: retransmissions
and control packets arrive. XOR and CART + FEC both send one parity packet.
Part 2 adds the XOR rivals of A4 to the channels of 1_cart_fec.py.
"""
import json
import random
import statistics
import sys

from cart.baselines.hybrid import HybridFormat
from cart.baselines.methods import CART_FEC, FULL, RS_FULL, XOR_FULL, XOR_SMALL, fixed_parity, hybrid, rival
from cart.baselines.plain import PlainFormat
from cart.baselines.solver import parity_recovery
from cart.core.packetizer import PacketConfig
from cart.recovery.lm import MaskedLM
from cart.sim.experiment import CART, Channel, Message, run, run_one


class Exactly:
    """Loses the frames with the given numbers."""

    def __init__(self, numbers):
        self.numbers = set(numbers)  # a message starts at time 0, so packet i is in slot i

    def lost(self, slot: int) -> bool:
        return slot in self.numbers


class Drop(Channel):
    def loss(self, rng):
        numbers = self.__dict__.pop("numbers", ())  # first call: forward link; second: back, no loss
        return Exactly(numbers)


def main(cache: str) -> None:
    lm = MaskedLM(cache_path=cache)
    recovery = parity_recovery(lm)
    old = json.load(open("data/deney_2/items.json"))
    messages = [Message(f"d2-{i}", x["text"], tuple(x["hist"]), "deney2") for i, x in enumerate(old)]
    one = fixed_parity(1)
    plain = PlainFormat(FULL, one, "xor")
    methods = [("cart", CART, PacketConfig()), ("xor, 1 parity", rival("xor-1", plain), plain),
               ("cart-fec, 1 parity", hybrid("cart-fec-1", HybridFormat(one)), HybridFormat(one))]
    def packets(format_, m):
        return len(format_.packetize(0, lm.tokenizer.tokenize_message(m.text)))

    # The same messages for all: at least 5 packets with every method, so 3 losses are not most of it.
    long = [m for m in messages if all(packets(f, m) >= 5 for _, _, f in methods)]
    for k in (0, 1, 2, 3):
        print(f"\n## exactly {k} packets lost")
        for name, method, format_ in methods:
            rows = []
            for m in long:
                count = packets(format_, m)
                channel = Drop(f"exactly-{k}")
                channel.__dict__["numbers"] = random.Random(f"{m.id}/{k}").sample(range(count), k)
                rows.append(run_one(method, m, channel, lm.tokenizer, recovery))
            print(f"{name:20} n={len(rows)} no request={statistics.mean(not r.waited for r in rows):6.1%} "
                  f"mean={statistics.mean(r.time_ms for r in rows):4.0f} ms "
                  f"first packets={statistics.mean(r.data_frames - r.resent_packets - r.probes for r in rows):.1f}", flush=True)
    for channel in (Channel("iid-0.05", 0.05), Channel("iid-0.1", 0.1), Channel("iid-0.2", 0.2), Channel("burst3-0.1", 0.1, 3)):
        print(f"\n## {channel.name}")
        for method in (CART, XOR_SMALL, XOR_FULL, RS_FULL, CART_FEC):
            rows = list(run([method], messages, [channel], lm.tokenizer, recovery))
            print(f"{method.name:10} n={len(rows)} waited={statistics.mean(r.waited for r in rows):6.1%} "
                  f"mean={statistics.mean(r.time_ms for r in rows):4.0f} ms "
                  f"frames={statistics.mean(r.data_frames + r.control_frames for r in rows):.1f}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
