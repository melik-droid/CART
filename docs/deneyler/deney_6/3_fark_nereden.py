"""DENEY_6, section 5: where the time difference cart-fec minus rs-full comes from. Made after the results were seen.

    python docs/deneyler/deney_6/3_fark_nereden.py > docs/deneyler/deney_6/sonuc_3.txt

Per list: pairs used, then per group (number of pairs, contribution to the mean in ms, mean within the group).
model: the model ran in cart-fec. probe: it did not, but a sender got no answer and asked. other: the rest.
"""
from cart.analysis.sionna import read_rows
import collections
import statistics as st

rows=read_rows("docs/deneyler/deney_6/satirlar.csv.gz")
L={'agent','free','support'}
by=collections.defaultdict(dict)
for r in rows:
    if r.method in('cart-fec','rs-full'): by[(r.channel,r.source in L)].setdefault((r.message,r.seed),{})[r.method]=r
for (c,lg),d in by.items():
    n = 0
    g = collections.defaultdict(list)
    for p in d.values():
        a,b=p['cart-fec'],p['rs-full']
        if not(a.delivered and b.delivered): continue
        n+=1
        k='model' if a.recover_calls else ('probe' if a.probes or b.probes else 'other')
        g[k].append(a.time_ms-b.time_ms)
    print(('long ' if lg else 'short'),c[7:],n,{k:(len(v),round(sum(v)/n,1),round(st.mean(v))) for k,v in g.items()})
