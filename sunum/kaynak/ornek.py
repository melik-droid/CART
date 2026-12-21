"""Numbers behind slides 3, 5, 8 and 9: one real message, with losses that we chose.

    PYTHONPATH=src python sunum/kaynak/ornek.py lm.sqlite > sunum/kaynak/ornek.txt

Run from the repository root, with ".[lm]" installed. Message: the third one of the first
conversation in data/b2/iot.jsonl. Link: the robust one of the main experiment (10 kbps, RTT 600 ms).
"""
import json
import math
import sys

from cart.baselines import erasure
from cart.baselines.hybrid import Slots, hash_tokens_of
from cart.baselines.methods import CART_FEC, TCP_FULL
from cart.baselines.solver import ParityRecoverer
from cart.core.events import Deliver, Timing
from cart.core.packet import DataPacket, decode
from cart.recovery.lm import MaskedLM
from cart.recovery.tokenizer import ModernBertTokenizer
from cart.sim.clock import Simulator
from cart.sim.link import LinkConfig
from cart.sim.loss import NoLoss
from cart.sim.session import SimHost, connect

LINK = LinkConfig(frame_bytes=85, rtt_ms=600.0, rate_bps=10_000)


def deliver_ms(method, tokenizer, text, history, dropped=(), recoverer=None):
    """Delivery time of one message when the first copies of these packets are lost."""
    sim = Simulator()
    timing = Timing(rtt_ms=LINK.rtt_ms, frame_ms=LINK.frame_ms, frame_bytes=LINK.frame_bytes)
    a, b = (SimHost(sim, method.endpoint(tokenizer, timing), recoverer) for _ in range(2))
    for host in (a, b):
        host.endpoint.history.extend(history)
    connect(sim, a, b, LINK, NoLoss(), NoLoss())
    deliver, left = a.link.deliver, set(dropped)

    def lossy(data):
        packet = decode(data)
        if isinstance(packet, DataPacket) and packet.header.packet_no in left:
            left.discard(packet.header.packet_no)
            return
        deliver(data)

    a.link.deliver = lossy
    a.send(text)
    sim.run()
    [(at, event)] = [(t, e) for t, e in b.events if isinstance(e, Deliver)]
    assert event.text == text
    return at, event.stats


tok = ModernBertTokenizer()
messages = json.loads(open("data/b2/iot.jsonl").readline())["messages"][:3]
text, history = messages[2], messages[:2]
ids = [t for t, _ in tok.tokenize_message(text)]
slots = Slots(len(ids), 39)
lm = MaskedLM(cache_path=sys.argv[1], tokenizer=tok)
print(f"message: {text}\ntokens {len(ids)}, data packets {slots.packets}, parity packets 1")

print("\n# delivery time, ms (slide 3)")
print("retransmission only, no loss      ", round(deliver_ms(TCP_FULL, tok, text, history)[0]))
print("retransmission only, packet 1 lost", round(deliver_ms(TCP_FULL, tok, text, history, [1])[0]))
at, stats = deliver_ms(CART_FEC, tok, text, history, [0, 2], ParityRecoverer(lm))
print(f"CART + FEC, packets 0 and 2 lost   {at:.0f} (model {stats.recover_ms:.0f}, requests {stats.requests})")

lost = {p for d in (0, 2) for p in slots.of[d] if p is not None and p < len(ids)}
places = sorted(lost)
known = [None if p in lost else t for p, t in enumerate(ids)]
candidates = dict(zip(places, lm.predict(known, places, history).candidates))
first = {p: max(c, key=c.get) for p, c in candidates.items()}
print(f"\n# packets 0 and 2 lost: {len(lost)} tokens, first guess right {sum(first[p] == ids[p] for p in lost)}")

print("\n# one sentence of it (slide 5)")
start = next(p for p, t in enumerate(ids) if tok.decode([t]) == " The")
end = next(p for p in range(start, len(ids)) if tok.decode([ids[p]]) == "." and tok.decode([ids[p + 1]]) == " Gust")
span = range(start, end + 1)
print("sent       ", tok.decode([ids[p] for p in span]))
print("received   ", "".join(" ___" if p in lost and tok.decode([ids[p]])[0] == " " else "_" if p in lost
                             else tok.decode([ids[p]]) for p in span))
print("first guess", tok.decode([first.get(p, ids[p]) for p in span]))
print("lost here", sum(p in lost for p in span), "first guess right", sum(first[p] == ids[p] for p in span if p in lost))
drop = next(p for p in span if tok.decode([ids[p]]) == " drop")
for t, lp in sorted(candidates[drop].items(), key=lambda kv: -kv[1])[:3]:
    print(f"  for 'drop': {tok.decode([t])!r} {math.exp(lp):.3f}")

print("\n# one equation (slide 9)")
sent = ids + hash_tokens_of(ids)
slot = next(j for j in range(slots.size) if slots.of[2][j] is not None and tok.decode([sent[slots.of[2][j]]]) == "15")
column = [slots.of[d][slot] for d in range(4)]
factor = [erasure.rs_factor(4, d) for d in range(4)]
print("slot", slot, [(d, tok.decode([sent[p]]), sent[p]) for d, p in enumerate(column)])
total = 0
for f, p in zip(factor, column):
    total ^= erasure.times(f, sent[p])
rest = total ^ erasure.times(factor[1], sent[column[1]]) ^ erasure.times(factor[3], sent[column[3]])
inverse = erasure.inverse_matrix([[factor[2]]])[0][0]
for t, lp in sorted(candidates[column[0]].items(), key=lambda kv: -kv[1])[:4]:
    other = erasure.times(inverse, rest ^ erasure.times(factor[0], t))
    p = math.exp(candidates[column[2]][other]) if other in candidates[column[2]] else 0.0
    print(f"  guess {tok.decode([t])!r} {math.exp(lp):.3f} -> {tok.decode([other])!r}, model there {p:.3f}")
print("  model alone, for '15':", [(tok.decode([t]), round(math.exp(lp), 3))
      for t, lp in sorted(candidates[column[2]].items(), key=lambda kv: -kv[1])[:3]])
