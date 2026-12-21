"""Extra check behind slide 6: does dealing the tokens out help the model's first guess?

    PYTHONPATH=src python sunum/kaynak/dagitim.py lm.sqlite > sunum/kaynak/dagitim.txt

Run from the repository root, with ".[lm]" installed. Same message, history and model as ornek.py.
Two of the four data packets are lost, once with the layout of CART + FEC and once with the tokens
packed in text order. Only the model's first guess is counted: no parity, no hash, no second pass.
One message, so this is an illustration and not a result.
"""
import itertools
import json
import sys

from cart.baselines.hybrid import Slots
from cart.recovery.lm import MaskedLM
from cart.recovery.tokenizer import ModernBertTokenizer

tok = ModernBertTokenizer()
messages = json.loads(open("data/b2/iot.jsonl").readline())["messages"][:3]
text, history = messages[2], messages[:2]
ids = [t for t, _ in tok.tokenize_message(text)]
slots = Slots(len(ids), 39)
lm = MaskedLM(cache_path=sys.argv[1], tokenizer=tok)

# packet -> positions; positions from len(ids) on are the message hash, in both layouts
dealt = [{p for p in row if p is not None} for row in slots.of]
in_order = [set(range(d * slots.size, (d + 1) * slots.size)) for d in range(slots.packets)]


def first_guess(layout, dropped):
    lost = sorted(p for d in dropped for p in layout[d] if p < len(ids))
    known = [None if p in lost else t for p, t in enumerate(ids)]
    best = [max(c, key=c.get) for c in lm.predict(known, lost, history).candidates]
    gaps = [len(list(g)) for hole, g in itertools.groupby(t is None for t in known) if hole]
    return sum(b == ids[p] for b, p in zip(best, lost)), len(lost), max(gaps)


print(f"message of {len(ids)} tokens, {slots.packets} data packets; first guess right / lost tokens (longest gap)")
print("packets lost   dealt out          in text order")
total = [0, 0, 0, 0]
for dropped in itertools.combinations(range(slots.packets), 2):
    a, b = first_guess(dealt, dropped), first_guess(in_order, dropped)
    total = [x + y for x, y in zip(total, (*a[:2], *b[:2]))]
    note = "  <- the losses of slide 5" if dropped == (0, 2) else ""
    print(f"{dropped[0]} and {dropped[1]}        {a[0]:3}/{a[1]} {a[0] / a[1]:4.0%} ({a[2]:2})     {b[0]:3}/{b[1]} {b[0] / b[1]:4.0%} ({b[2]:2}){note}")
print(f"all pairs      {total[0]:3}/{total[1]} {total[0] / total[1]:4.0%}        {total[2]:3}/{total[3]} {total[2] / total[3]:4.0%}")
