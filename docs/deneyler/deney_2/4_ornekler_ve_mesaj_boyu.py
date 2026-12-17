import re
m=MLM("answerdotai/ModernBERT-large")
CAP=[]; _rec=record
def record(C,T): CAP.append((C,T)); return _rec(C,T)
r_=random.Random(7)
print("=== EXAMPLES (random, not hand picked)")
for s in("agent","support","free"):
    ids=[i for i,x in enumerate(items) if x["src"]==s]
    for i in r_.sample(ids,4):
        x=items[i]; j=picks(x,i,8,1)[0]; g=gaps(x,8,j); CAP.clear(); r=m.run(x,g,3); C,T=CAP[0]
        print(f"\n##{s} item{i} words={len(x['words'])} packets={math.ceil((len(x['exact'])-sum(x['exact']))/8)} rank={r['rank']:.0f} OK={r['rank']<=1e5}" if r['rank']<INF else f"\n##{s} item{i} words={len(x['words'])} rank=inf OK=False")
        print("GAPPED:"," ".join("____" if a in set(g) else w for a,w in enumerate(x["words"])))
        for c,t in zip(C,T):
            d=lambda q:m.tok.decode(list(q)).strip(); ks=[k for k,_ in c]
            print("  true:",d(t),"| place:",ks.index(t)+1 if t in ks else ">100","| top3:",[(d(k),round(math.exp(v),2)) for k,v in c[:3]])
print("\n=== MESSAGE LENGTH")
EX=re.compile(r"\d|https?:|www\.|@|[{}<>_\\/$%#=]|^[A-Z]{2,}\W*$"); B=((15,30),(30,60),(60,100)); P={(s,b):[] for s in("agent","free") for b in B}
for x in items:
    if x["src"]=="support": continue
    for q in range(1,len(x["hist"])):
        w=x["hist"][q].split()
        for b in B:
            if b[0]<=len(w)<b[1] and x["hist"][q].isascii(): P[(x["src"],b)].append(dict(src=x["src"],hist=x["hist"][:q],words=w,exact=[bool(EX.search(a)) for a in w])); break
for (s,b),z in P.items():
    z=r_.sample(z,min(150,len(z)))
    for w in(4,8):
        R=[]
        for i,x in enumerate(z):
            t=len(x["exact"])-sum(x["exact"]); n=math.ceil(t/w)
            if n<2: continue
            j=picks(x,i,w,1)[0]; R.append((m.run(x,gaps(x,w,j),3),n))
        if R: print(f"{s} len {b} w={w} n={len(R)} packets={np.mean([n for _,n in R]):.1f} p(1e3)={np.mean([r['rank']<=1e3 for r,_ in R]):.3f} p(1e5)={np.mean([r['rank']<=1e5 for r,_ in R]):.3f}",flush=True)
print("EXDONE")
