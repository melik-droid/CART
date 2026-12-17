import json,math
from math import comb
T=json.load(open("data/deney_2/token.json"))["burst1|token"]
it=json.load(open("data/deney_2/items.json"))
tk=sum(r["tk"] for r in T)/len(T)
pk=[math.ceil((len(x["exact"])-sum(x["exact"]))/8) for x in it]; by=sum(len(x["text"]) for x in it)/len(it)
print("tokens/packet %.1f  packets/msg %.1f  text bytes/packet %.1f"%(tk,sum(pk)/len(pk),by/(sum(pk)/len(pk))))
J={0:1,1:.949,2:.913,3:.889,4:.855,5:.820}; joint=lambda k:J.get(k,max(0,.82-.035*(k-5)))
ok=lambda n,r,q:sum(comb(n+r,i)*q**i*(1-q)**(n+r-i) for i in range(r+1))
cart=lambda n,q:sum(comb(n,k)*q**k*(1-q)**(n-k)*joint(k) for k in range(n+1))
H,D=8,4
for n in(17,25):
    toks=n*tk; textp=H+by/(sum(pk)/len(pk)); idp=H+2*tk
    rt=int(n*D//textp); ri=int(n*D//idp)
    full=math.ceil(toks/((85-H)//2)); rf=max(1,round(n*D/85))
    print(f"\nn={n} small packets: text packet {textp:.0f}B -> parity {n*D/textp:.2f}; token-id packet {idp:.0f}B -> parity {n*D/idp:.2f}; full 85B frames with token ids: {full} packets, parity {rf}")
    print("bytes: CART text",round(n*(textp+D)),"CART ids",round(n*(idp+D)),"full frames ids",round(full*H+2*toks),"+parity",round((full+rf)*H+2*toks+rf*77))
    for q in(.01,.02,.05,.1): print(f" loss {q:.0%}: CART {cart(n,q):.0%} | RS text budget({max(1,round(n*D/textp))}) {ok(n,max(1,round(n*D/textp)),q):.0%} | RS id budget({ri}) {ok(n,ri,q):.0%} | full frames TCP {ok(full,0,q):.0%} RS({rf}) {ok(full,rf,q):.0%}")
