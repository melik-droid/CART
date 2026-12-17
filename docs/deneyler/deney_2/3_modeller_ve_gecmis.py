import traceback, heapq, hashlib, itertools
def step(f):
    try: f()
    except Exception: traceback.print_exc()
print("=== A masked, w=8 N=3")
for name in("FacebookAI/roberta-base","FacebookAI/roberta-large","answerdotai/ModernBERT-large","answerdotai/ModernBERT-base"):
    m=MLM(name); step(lambda:evaluate(m,name.split("/")[1],8,3)); 
    if not name.endswith("ModernBERT-base"): m=None; free()
mb=m
print("=== B ModernBERT-base: words per packet, history")
for w in(4,6,12): step(lambda:evaluate(mb,"ModernBERT-base",w,3))
for N in(0,1,10): step(lambda:evaluate(mb,"ModernBERT-base",8,N))
print("=== C several packets lost at once (w=8,N=3): per-packet p")
for w in(8,12):
  for L in(1,2,3,5):
    R=[]
    for i,x in enumerate(items):
        js=picks(x,i,w,L)
        if len(js)<L: continue
        gl=[gaps(x,w,j) for j in js]; allg=sorted(sum(gl,[])); cap=[]
        old=record
        def record(C,T): cap.append((C,T)); return {}
        mb.run(x,allg,3); record=old; C,T=cap[0]; ix={g:q for q,g in enumerate(allg)}
        ok=[rank([C[ix[g]] for g in gg],[T[ix[g]] for g in gg])<=1e5 for gg in gl]; R.append((np.mean(ok),all(ok)))
    print(f"w={w} lost={L} n={len(R)} per-packet p={np.mean([r[0] for r in R]):.3f} all recovered={np.mean([r[1] for r in R]):.3f}",flush=True)
print("=== D real digest search, cap 1e5, 4-byte digest")
def search(C,T,cap=100000):
    dec=[[(mb.tok.decode(list(c)).strip(),lp) for c,lp in cc] for cc in C]; tw=" ".join(mb.tok.decode(list(t)).strip() for t in T)
    H=lambda q:hashlib.blake2b(q.encode(),digest_size=4).digest(); tgt=H(tw); n=len(dec)
    start=(0,)*n; heap=[(-sum(d[0][1] for d in dec),start)]; seen={start}; k=0
    while heap and k<cap:
        s_,ix=heapq.heappop(heap); k+=1; t=" ".join(dec[a][b][0] for a,b in enumerate(ix))
        if H(t)==tgt: return k,t==tw
        for a in range(n):
            b=ix[a]+1
            if b<len(dec[a]):
                nx=ix[:a]+(b,)+ix[a+1:]
                if nx not in seen: seen.add(nx); heapq.heappush(heap,(s_+dec[a][b-1][1]-dec[a][b][1],nx))
    return k,None
def D_():
    out=[]
    for i,x in enumerate(items):
        if i%150>=50: continue
        cap=[]; global record; old=record
        record=lambda C,T:(cap.append((C,T)),{})[1]
        mb.run(x,gaps(x,8,picks(x,i,8,1)[0]),3); record=old; C,T=cap[0]
        t=time.perf_counter(); k,v=search(C,T); out.append((k,v,(time.perf_counter()-t)*1e3,rank(C,T)<=1e5))
    acc=[o for o in out if o[1]]; print("n",len(out),"accepted correct",len(acc)/len(out),"FALSE accepts",sum(o[1] is False for o in out),"rank-estimate p",np.mean([o[3] for o in out]))
    print("search ms: accepted median",np.median([o[2] for o in acc]),"p90",np.percentile([o[2] for o in acc],90),"| failed median",np.median([o[2] for o in out if not o[1]] or [0]),"| tries median (accepted)",np.median([o[0] for o in acc]))
step(D_)
print("=== CPU latency ModernBERT-base / roberta-base")
import os; print("cpu threads",torch.get_num_threads(),os.cpu_count())
mb=m=None; free()
print("=== E generative models on first 50 per source (w=8,N=3)")
m=CLM("Qwen/Qwen2.5-0.5B"); step(lambda:evaluate(m,"Qwen2.5-0.5B",8,3,limit=50)); m=None; free()
m=T5("google-t5/t5-base"); step(lambda:evaluate(m,"t5-base",8,3,limit=50))
def tg():
    ts=[]
    for i,x in list(enumerate(items))[::20]:
        gs=set(gaps(x,8,0)); b=[];q=0
        for a,w in enumerate(x["words"]):
            if a in gs: b.append(m.sen[q]); q+=1
            else: b+=m.word(w)
        h=m.hist(x,3,[]); ids=torch.tensor([(h[-(1023-len(b)):])+b+[1]],device=D); torch.cuda.synchronize(); t=time.perf_counter(); m.m.generate(input_ids=ids,max_new_tokens=48); torch.cuda.synchronize(); ts.append((time.perf_counter()-t)*1e3)
    print("t5 greedy-only (top-1) ms median",np.median(ts[1:]))
step(tg); m=None; free()
print("=== paired comparison on the same 150 packets")
for k in list(RES):
    n,w,N=k.split("|")
    if (w,N)!=("8","3"): continue
    z=[r for r in RES[k] if r["item"]%150<50]; print(n,"p(1e5)=",round(np.mean([r["rank"]<=1e5 for r in z]),3),"top1",round(sum(r["t1"] for r in z)/sum(r["n"] for r in z),3),"n",len(z))
print("DONE")
