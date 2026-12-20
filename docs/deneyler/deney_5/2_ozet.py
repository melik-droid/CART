"""Tables for DENEY_5 from the rows of 1_ana_deney.py.

    python docs/deneyler/deney_5/2_ozet.py docs/deneyler/deney_5/satirlar.csv.gz > docs/deneyler/deney_5/sonuc_2.txt

Groups: short = B2 final (camel, iot), long = held-out long messages (agent, free, support).
Paired differences: same message and seed, CART + FEC minus the rival with the same parity budget.
"""
import gzip
import os
import sys
import tempfile

from cart.analysis.stats import cdf, paired_diff, select, time_by
from cart.sim.experiment import read_csv

GROUPS = {"kisa": {"camel", "iot"}, "uzun": {"agent", "free", "support"}}
PAIRS = (("cart-fec", "rs-full"), ("cart-fec-2", "rs-2"), ("cart-fec-equal", "rs-equal"))
METHODS = ("cart", "cart-fec", "rs-full", "cart-fec-2", "rs-2", "cart-fec-equal", "rs-equal", "tcp-full")
CHANNELS = [(0.0, 0.0, 600.0), (0.02, 0.0, 600.0), (0.05, 0.0, 600.0), (0.1, 0.0, 600.0), (0.2, 0.0, 600.0),
            (0.1, 3.0, 600.0), (0.1, 6.0, 600.0), (0.1, 0.0, 300.0), (0.1, 0.0, 900.0)]

path = sys.argv[1]
if path.endswith(".gz"):
    tmp = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
    tmp.write(gzip.open(path).read())
    tmp.close()
    rows = read_csv(tmp.name)
    os.unlink(tmp.name)
else:
    rows = read_csv(path)
print(f"{len(rows)} rows, recovery {sorted({r.recovery for r in rows})}, seeds {sorted({r.seed for r in rows})}")

for group, sources in GROUPS.items():
    rs = [r for r in rows if r.source in sources]
    print(f"\n=== {group}: {len({r.message for r in rs})} messages, sources {sorted(sources)}")
    print("channel (loss, burst, rtt) | mean ms per method | finished without waiting (%)")
    for loss, burst, rtt in CHANNELS:
        sel = select(rs, loss_rate=loss, burst=burst, rtt_ms=rtt)
        if not sel:
            continue
        means = {m: p[0].mean for m, p in time_by(sel, "loss_rate").items()}
        waits = {m: v[1] for m, v in cdf(sel).items()}
        cells = "  ".join(f"{m} {means.get(m, float('nan')):.0f}/{100 * waits.get(m, float('nan')):.1f}" for m in METHODS)
        print(f"({loss:g}, {burst:g}, {rtt:g}) | {cells}")
    print("paired: CART + FEC minus rival, ms (95% half width) [pairs, dropped]")
    for loss, burst, rtt in CHANNELS:
        parts = []
        for m, r in PAIRS:
            mean, half, n, dropped = paired_diff(rs, m, r, loss_rate=loss, burst=burst, rtt_ms=rtt)
            parts.append(f"{m}-{r} {mean:+.1f} ± {half:.1f} [{n}, {dropped}]")
        print(f"({loss:g}, {burst:g}, {rtt:g}) | " + "  ".join(parts))
