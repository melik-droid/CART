"""Tables for DENEY_6 from the rows of 1_ana_deney.py.

    python docs/deneyler/deney_6/2_ozet.py docs/deneyler/deney_6/satirlar.csv.gz > docs/deneyler/deney_6/sonuc_2.txt

Groups as in DENEY_5. Differences: same message and seed, CART + FEC minus the rival with the same
parity budget. Intervals resample the 80 simulated users of a list (cluster bootstrap); the
"independent" half width treats every pair as independent, as DENEY_5 did.
"""
import statistics
import sys
from functools import lru_cache

from cart.analysis.sionna import cluster_diff, read_rows, start_terminal
from cart.analysis.stats import paired_diff

GROUPS = {"uzun": {"agent", "free", "support"}, "kisa": {"camel", "iot"}}
PAIRS = (("cart-fec", "rs-full"), ("cart-fec-2", "rs-2"), ("cart-fec-equal", "rs-equal"), ("cart-fec", "cart"),
         ("cart-fec", "rs-2"))
METHODS = ("cart", "cart-fec", "rs-full", "cart-fec-2", "rs-2", "cart-fec-equal", "rs-equal", "tcp-full")

rows = read_rows(sys.argv[1])
channels = list(dict.fromkeys(r.channel for r in rows))
print(f"{len(rows)} rows, {len(channels)} lists, recovery {sorted({r.recovery for r in rows})}, "
      f"seeds {sorted({r.seed for r in rows})}, hash failures {sum(r.hash_failures for r in rows)}")
terminal = lru_cache(maxsize=None)(start_terminal)


def user(r):
    return terminal(r.message, r.seed)


for group, sources in GROUPS.items():
    by = {c: {m: [] for m in METHODS} for c in channels}
    for r in rows:
        if r.source in sources:
            by[r.channel][r.method].append(r)
    print(f"\n=== {group}: {len({r.message for r in by[channels[0]]['cart']})} messages")
    print("list (loss) | method: mean ms / waited % / undelivered % / frames")
    for c in channels:
        print(f"{c} ({by[c]['cart'][0].loss_rate:.1%})")
        for m, g in by[c].items():
            print(f"  {m:14} {statistics.fmean(r.time_ms for r in g if r.delivered):6.0f} "
                  f"{100 * statistics.fmean(r.waited for r in g):6.1f} "
                  f"{100 * statistics.fmean(not r.delivered for r in g):6.2f} "
                  f"{statistics.fmean(r.data_frames + r.control_frames for r in g):6.1f}")
    print("\ndifferences: ms [95% by user] (independent half width; pairs, dropped) | waited, points | delivered, points")
    for c in channels:
        print(c)
        for m, rival in PAIRS:
            pair = by[c][m] + by[c][rival]
            t = cluster_diff(pair, m, rival, user)
            w = cluster_diff(pair, m, rival, user, lambda r: 100.0 * r.waited)
            d = cluster_diff(pair, m, rival, user, lambda r: 100.0 * r.delivered)
            half = paired_diff(pair, m, rival)[1]
            print(f"  {m + ' - ' + rival:26} {t.mean:+7.1f} [{t.low:+.1f}, {t.high:+.1f}] (±{half:.1f}; {t.n}, {t.dropped})"
                  f" | {w.mean:+.1f} [{w.low:+.1f}, {w.high:+.1f}] | {d.mean:+.2f} [{d.low:+.2f}, {d.high:+.2f}]")
    print("\nmodel use of cart-fec: messages with a call, blocks recovered / tried, mean ms per call")
    for c in channels:
        g = by[c]["cart-fec"]
        used = [r for r in g if r.recover_calls]
        calls = sum(r.recover_calls for r in used)
        print(f"  {c}: {len(used)} / {len(g)}, {sum(r.blocks_recovered for r in g)} / {sum(r.blocks_tried for r in g)}, "
              f"{sum(r.recover_ms for r in used) / max(calls, 1):.0f}")
