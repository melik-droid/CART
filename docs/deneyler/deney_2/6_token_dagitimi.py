sp=set(m.tok.all_special_ids); ANY=torch.minimum(torch.zeros(1,device=D),torch.maximum(m.st,m.co))  # any printable non-special token
def run_tok(words_ids,lost,h):
    """words_ids: list of token ids of the whole text; lost: positions masked; one mask per token, count known"""
    b=list(words_ids); room=m.max-2-len(b); hh=h[-room:] if h else []; ids=[m.cls]+hh+b+[m.sep]; off=1+len(hh)
    for p in lost: ids[off+p]=m.tok.mask_token_id
    torch.cuda.synchronize(); t0=time.perf_counter(); x=torch.tensor([ids],device=D)
    lo=m.m(input_ids=x,attention_mask=torch.ones_like(x)).logits[0,torch.tensor([off+p for p in lost],device=D)].float()
    v,ix=(torch.log_softmax(lo,-1)+ANY).topk(100,-1); v=v.tolist(); ix=ix.tolist()
    return [[((a,),c) for a,c in zip(i,q)] for i,q in zip(ix,v)],(time.perf_counter()-t0)*1e3
def rec_tok(x,mode,kind,lost_send):
    ids=[];own=[]
    for i,w in enumerate(x["words"]):
        t=m.word(w); own+=[i]*len(t); ids+=t
    h=m.hist(x,3,[m.sep])
    if mode=="token":
        fr=[p for p,o in enumerate(own) if not x["exact"][o]]; n=math.ceil((len(x["exact"])-sum(x["exact"]))/8); P=[fr[i::n] for i in range(n)]
        if kind=="wide" and n>1:
            ref=layout(x,"wide"); t=[i for i,e in enumerate(x["exact"]) if not e]; P=[P[t.index(q[0])] for q in ref]
    else:
        P=[[p for p,o in enumerate(own) if o in set(q)] for q in layout(x,kind)]
    pk=[P[a] for a in lost_send]; left=list(range(len(pk))); first=None; ms=0
    for ps in range(4):
        g=sorted(sum((pk[a] for a in left),[])); C,d=run_tok(ids,g,h); ms+=d; ix={q:i for i,q in enumerate(g)}
        rk={a:rank([C[ix[q]] for q in pk[a]],[(ids[q],) for q in pk[a]]) for a in left}
        if first is None: first=[rk[a] for a in left]; ms1=ms
        new=[a for a in left if rk[a]>CAP]
        if len(new)==len(left) or not new: left=new; break
        left=new
    return dict(first=[None if v==INF else v for v in first],left=len(left),k=len(pk),ms1=ms1,ms=ms,tk=np.mean([len(q) for q in pk]))
TR={}
def go2(ids):
    for B in(1,2,3,5):
        r_=random.Random(100+B); pats=[(i,list(range(s,s+B))) for i in ids for s in [r_.randrange(npk(i)-B+1)]]; kind="inter" if B==1 else "wide"
        for mode in("wordcount","token"):
            R=[dict(rec_tok(items[i],mode,kind,l),item=i,src=items[i]["src"]) for i,l in pats]; TR[f"burst{B}|{mode}"]=R; json.dump(TR,open("/content/token.json","w"))
            ok=lambda v,c:v is not None and v<=c; k=sum(r["k"] for r in R)
            f=lambda Z,c:sum(ok(v,c) for r in Z for v in r["first"])/sum(r["k"] for r in Z)
            print(f"burst{B} {kind} {mode:9s} n={len(R)} p3000={f(R,3000):.3f} p1e3={f(R,1e3):.3f} p1e5={f(R,1e5):.3f} | all 1-pass={np.mean([all(ok(v,CAP) for v in r['first']) for r in R]):.3f} iterated={np.mean([r['left']==0 for r in R]):.3f} | LM {np.median([r['ms1'] for r in R]):.0f}ms tok/pkt={np.mean([r['tk'] for r in R]):.1f} | "+" ".join(f"{s}={f([r for r in R if r['src']==s],3000):.2f}" for s in("agent","free","support")),flush=True)

go2(list(range(450)))
