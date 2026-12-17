CAPT=[]
def record(C,T): CAPT.append((C,T)); return {}
m=MLM("answerdotai/ModernBERT-large"); CAP=3000
def layout(x,kind,w=8):
    """list of packets in SEND order, each a list of word indices"""
    t=[i for i,e in enumerate(x["exact"]) if not e]; n=math.ceil(len(t)/w)
    if kind=="contig": return [t[w*i:w*i+w] for i in range(n)]
    P=[t[i::n] for i in range(n)]
    if kind=="inter": return P
    if kind=="half":
        h=(n+1)//2; o=[]
        for i in range(h): o+=[i]+([i+h] if i+h<n else [])
        return [P[i] for i in o]
    if kind=="wide":
        c=lambda a:min(a%n,-a%n); best=max((s for s in range(1,n) if math.gcd(s,n)==1),key=lambda s:(min(c(s*k) for k in(1,2,3,4) if k<n),c(s)))
        return [P[(i*best)%n] for i in range(n)]
def recover(x,pk):
    """returns per packet: pass-1 rank, recovered after iterating; LM ms; number of passes; hash tries"""
    left=list(range(len(pk))); first=None; ms=0; tries=0; passes=0
    while left:
        g=sorted(sum((pk[a] for a in left),[])); CAPT.clear(); r=m.run(x,g,3); ms+=r["ms"]; passes+=1
        C,T=CAPT[0]; ix={q:i for i,q in enumerate(g)}
        rk={a:rank([C[ix[q]] for q in pk[a]],[T[ix[q]] for q in pk[a]]) for a in left}
        if first is None: first=[rk[a] for a in range(len(pk))]; tries1=sum(min(v,CAP) for v in rk.values()); ms1=ms
        tries+=sum(min(v,CAP) for v in rk.values()); new=[a for a in left if rk[a]>CAP]
        if len(new)==len(left) or passes==4: left=new; break
        left=new
    return dict(first=[None if v==INF else v for v in first],left=len(left),k=len(pk),ms1=ms1,ms=ms,tries1=tries1,tries=tries,passes=passes)
BR={}
def cond(tag,kind,pats):
    R=[]
    for i,lost in pats:
        S=layout(items[i],kind); R.append(dict(recover(items[i],[S[a] for a in lost]),item=i,src=items[i]["src"]))
    BR[f"{tag}|{kind}"]=R; json.dump(BR,open("/content/burst.json","w"))
    ok=lambda v,c:v is not None and v<=c; k=sum(r["k"] for r in R)
    print(f"{tag:14s} {kind:7s} n={len(R)} packet p={sum(ok(v,CAP) for r in R for v in r['first'])/k:.3f} (1e5: {sum(ok(v,1e5) for r in R for v in r['first'])/k:.3f}) | all recovered 1-pass={np.mean([all(ok(v,CAP) for v in r['first']) for r in R]):.3f} iterated={np.mean([r['left']==0 for r in R]):.3f} iter packet p={1-sum(r['left'] for r in R)/k:.3f} | LM ms {np.mean([r['ms1'] for r in R]):.0f}/{np.mean([r['ms'] for r in R]):.0f}",flush=True)
def npk(i): x=items[i]; return math.ceil((len(x["exact"])-sum(x["exact"]))/8)
def go(ids):
    for B in(1,2,3,4,5):
        r_=random.Random(100+B); pats=[(i,list(range(s,s+B))) for i in ids for s in [r_.randrange(npk(i)-B+1)]]
        for kind in(("contig","inter") if B==1 else("contig","inter","half","wide")): cond(f"burst{B}",kind,pats)
        if B>1: cond(f"random{B}","inter",[(i,sorted(r_.sample(range(npk(i)),B))) for i in ids])
    for q,L in((.05,2),(.1,3)):
        r_=random.Random(int(1000*q)); pats=[]; hit=tot=0
        for i in ids:
            while True:
                bad=r_.random()<q; lost=[]
                for a in range(npk(i)):
                    if bad: lost.append(a)
                    bad=(r_.random()>=1/L) if bad else (r_.random()<q/(1-q)/L)
                tot+=1
                if lost: hit+=1; break
        # P(loss) over all draws, patterns kept only if something was lost
            pats.append((i,lost))
        print(f"GE loss={q} burst={L}: P(message hit)={hit/tot:.3f} mean lost given hit={np.mean([len(l) for _,l in pats]):.2f}")
        for kind in("contig","inter","half","wide"): cond(f"GE{q}/{L}",kind,pats)
# structural checks
for x in items:
    base=sorted(i for i,e in enumerate(x["exact"]) if not e)
    for k in("contig","inter","half","wide"): assert sorted(sum(layout(x,k),[]))==base
print("layout ok; packets min/mean/max",min(map(npk,range(450))),np.mean(list(map(npk,range(450)))),max(map(npk,range(450))))
x=dict(exact=[False]*112); print("send order n=14 half",[p[0]+1 for p in layout(x,"half")],"wide",[p[0]+1 for p in layout(x,"wide")])
go(list(range(450)))
