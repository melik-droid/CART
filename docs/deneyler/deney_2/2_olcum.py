import json, time, copy, math, numpy as np, torch, gc, random
from collections import Counter, defaultdict
from transformers import AutoTokenizer, AutoModelForMaskedLM, AutoModelForCausalLM, AutoModelForSeq2SeqLM
D="cuda"; items=json.load(open("/content/items.json"))
INF=float("inf"); torch.set_grad_enabled(False)

def gaps(x,wpp,j):
    t=[i for i,e in enumerate(x["exact"]) if not e]; n=math.ceil(len(t)/wpp)
    return t[j%n::n]
def picks(x,idx,wpp,k):
    t=len(x["exact"])-sum(x["exact"]); n=math.ceil(t/wpp); r=random.Random(idx*1000+wpp)
    return r.sample(range(n),min(k,n))

def rank(cands,truth,bin=0.02):
    """number of candidate combinations at least as likely as the true one (inf if truth not listed)"""
    tot=0.; ds=[]
    for c,t in zip(cands,truth):
        lp=dict(c).get(t)
        if lp is None: return INF
        top=c[0][1]; tot+=top-lp; ds.append(np.array([top-l for _,l in c]))
    B=int(tot/bin)+1; cnt=np.zeros(B+1); cnt[0]=1
    for d in ds:
        new=np.zeros_like(cnt)
        for b in (d/bin).astype(int):
            if b<=B: new[b:]+=cnt[:len(cnt)-b]
        cnt=new
    return float(cnt.sum())
def record(cands,truth):
    top=[[k for k,_ in c] for c in cands]
    return dict(n=len(truth),t1=sum(t==c[0] for c,t in zip(top,truth)),t5=sum(t in c[:5] for c,t in zip(top,truth)),
                all=sum(t in c for c,t in zip(top,truth)),rank=rank(cands,truth))

class Base:
    def word(s,w): return tuple(s.tok(" "+w,add_special_tokens=False).input_ids)
    def hist(s,x,N,sep):
        o=[]
        for h in (x["hist"][-N:] if N else []):
            for w in h.split(): o+=s.word(w)
            o+=sep
        return o

class MLM(Base):
    def __init__(s,name):
        s.tok=AutoTokenizer.from_pretrained(name); s.m=AutoModelForMaskedLM.from_pretrained(name,dtype=torch.float16).to(D).eval()
        V=s.m.config.vocab_size; ts=s.tok.convert_ids_to_tokens(list(range(len(s.tok)))); sp=set(s.tok.all_special_ids)
        ok=lambda i,t:t is not None and i not in sp and not t.startswith("[unused") and not t.startswith("<|") and not t.startswith("|||")
        st=torch.full((V,),-1e4); co=torch.full((V,),-1e4)
        for i,t in enumerate(ts):
            if not ok(i,t): continue
            if t.startswith("Ġ") and len(t)>1 and "Ġ" not in t[1:] and "Ċ" not in t: st[i]=0
            elif "Ġ" not in t and "Ċ" not in t and "ĉ" not in t: co[i]=0
        s.st=st.to(D); s.co=co.to(D)
        s.max=512 if "roberta" in name.lower() else 8192
        c=Counter(min(len(s.word(w)),4) for x in items for h in x["hist"][-2:] for w in h.split()); n=sum(c.values())
        s.lp=[math.log(c[L]/n) for L in(1,2,3)]; print(name,"word token-length dist",{k:round(v/n,3) for k,v in sorted(c.items())})
        s.cls=s.tok.cls_token_id; s.sep=s.tok.sep_token_id; s.K=100
    def run(s,x,g,N):
        gs=set(g); words=x["words"]; truth=[s.word(words[i]) for i in g]
        h=s.hist(x,N,[s.sep]); seqs=[];pos=[]
        for L in(1,2,3):
            b=[];p=[]
            for i,w in enumerate(words):
                if i in gs: p.append(len(b)); b+=[s.tok.mask_token_id]*L
                else: b+=s.word(w)
            room=s.max-2-len(b); hh=h[-room:] if room>0 and h else []
            seqs.append([s.cls]+hh+b+[s.sep]); pos.append([q+1+len(hh) for q in p])
        if max(map(len,seqs))>s.max: return None
        M=max(map(len,seqs)); torch.cuda.synchronize(); t0=time.perf_counter()
        ids=torch.full((3,M),s.tok.pad_token_id); at=torch.zeros((3,M),dtype=torch.long)
        for r,q in enumerate(seqs): ids[r,:len(q)]=torch.tensor(q); at[r,:len(q)]=1
        lo=s.m(input_ids=ids.to(D),attention_mask=at.to(D)).logits
        G=len(g); C=[[] for _ in g]
        for L,kk in((1,(100,)),(2,(40,40)),(3,(16,16,16))):
            P=torch.tensor(pos[L-1],device=D); acc=None
            for o in range(L):
                l=torch.log_softmax(lo[L-1,P+o].float(),-1)+(s.st if o==0 else s.co); v,ix=l.topk(kk[o],-1)
                if acc is None: acc=v; id_=ix[:,:,None]
                else:
                    acc=(acc[:,:,None]+v[:,None,:]).reshape(G,-1)
                    a=id_[:,:,None,:].expand(-1,-1,kk[o],-1); b=ix[:,None,:,None].expand(-1,a.shape[1],-1,-1)
                    id_=torch.cat([a,b],-1).reshape(G,-1,o+1)
            v,ix=acc.topk(min(100,acc.shape[1]),-1); sel=torch.gather(id_,1,ix[:,:,None].expand(-1,-1,L)).tolist(); v=(v+s.lp[L-1]).tolist()
            for q in range(G): C[q]+=[(tuple(a),b) for a,b in zip(sel[q],v[q]) if b>-60]
        C=[sorted(c,key=lambda z:-z[1])[:s.K] for c in C]
        dt=(time.perf_counter()-t0)*1e3
        return dict(record(C,truth),ms=dt,ntok=M)

class CLM(Base):
    def __init__(s,name):
        s.tok=AutoTokenizer.from_pretrained(name); s.m=AutoModelForCausalLM.from_pretrained(name,dtype=torch.float16).to(D).eval()
        V=s.m.config.vocab_size; ts=s.tok.convert_ids_to_tokens(list(range(len(s.tok))))
        st=torch.full((V,),-1e4); co=torch.full((V,),-1e4); en=torch.full((V,),-1e4); sp=set(s.tok.all_special_ids)
        for i,t in enumerate(ts):
            if t is None: continue
            if i in sp or t.startswith("<|"): en[i]=0
            elif t.startswith("Ġ") or t.startswith("Ċ"):
                en[i]=0
                if len(t)>1 and "Ġ" not in t[1:] and "Ċ" not in t and "_" not in t: st[i]=0
            elif "Ġ" not in t and "Ċ" not in t and "_" not in t: co[i]=0
        s.st,s.co,s.en=st.to(D),co.to(D),en.to(D); s.K=100
    def run(s,x,g,N,W=30):
        gs=set(g); words=x["words"]; truth=[s.word(words[i]) for i in g]; t=lambda q:s.tok(q,add_special_tokens=False).input_ids
        pr=s.hist(x,N,t("\n\n"))[-6000:]+t("\n\nText with some words replaced by ____:\n")
        for i,w in enumerate(words): pr+=s.word("____") if i in gs else s.word(w)
        pr+=t("\n\nThe same text with every missing word restored:\n")
        torch.cuda.synchronize(); t0=time.perf_counter(); past=None; pend=pr; C=[]
        for i,w in enumerate(words):
            if i not in gs: pend=pend+list(s.word(w)); continue
            if i>max(g): break
            o=s.m(input_ids=torch.tensor([pend],device=D),past_key_values=past,use_cache=True,logits_to_keep=1); past=o.past_key_values
            l=torch.log_softmax(o.logits[0,-1].float(),-1)+s.st; v,ix=l.topk(W); hyp=[(a,) for a in ix.tolist()]; sc=v
            br=copy.deepcopy(past); br.batch_repeat_interleave(W); fin=[]
            for step in range(3):
                o=s.m(input_ids=torch.tensor([[h[-1]] for h in hyp],device=D),past_key_values=br,use_cache=True); br=o.past_key_values
                l=torch.log_softmax(o.logits[:,-1].float(),-1); e=(sc+torch.logsumexp(l+s.en,-1)).tolist(); fin+=list(zip(hyp,e))
                if step==2: break
                z=(sc[:,None]+l+s.co).flatten(); v,ix=z.topk(W); r=ix//l.shape[1]; c=(ix%l.shape[1]).tolist(); rl=r.tolist()
                hyp=[hyp[a]+(b,) for a,b in zip(rl,c)]; sc=v; br.batch_select_indices(r)
            fin=sorted([f for f in fin if f[1]>-60],key=lambda z:-z[1])[:s.K]; C.append(fin); pend=list(fin[0][0])
        torch.cuda.synchronize(); dt=(time.perf_counter()-t0)*1e3
        return dict(record(C,truth),ms=dt,ntok=len(pr))

class T5(Base):
    def __init__(s,name):
        s.tok=AutoTokenizer.from_pretrained(name); s.m=AutoModelForSeq2SeqLM.from_pretrained(name).to(D).eval()
        V=s.m.config.vocab_size; st=torch.full((V,),-1e4); co=torch.full((V,),-1e4); s.sen=[s.tok.convert_tokens_to_ids(f"<extra_id_{i}>") for i in range(100)]
        bad=set(s.tok.all_special_ids)|set(s.sen)
        for i,t in enumerate(s.tok.convert_ids_to_tokens(list(range(32000)))):
            if i in bad or t is None: continue
            (st if t.startswith("▁") else co)[i]=0
        s.st,s.co=st.to(D),co.to(D); s.K=100
    def word(s,w): return tuple(s.tok(w,add_special_tokens=False).input_ids)
    def run(s,x,g,N,W=30):
        gs=set(g); truth=[s.word(x["words"][i]) for i in g]; b=[];q=0
        for i,w in enumerate(x["words"]):
            if i in gs: b.append(s.sen[q]); q+=1
            else: b+=s.word(w)
        h=s.hist(x,N,[]); room=1023-len(b); ids=(h[-room:] if h else [])+b+[1]
        torch.cuda.synchronize(); t0=time.perf_counter()
        enc=s.m.encoder(input_ids=torch.tensor([ids],device=D)).last_hidden_state; pre=[0]; C=[]
        from transformers.modeling_outputs import BaseModelOutput
        def dec(hy): 
            e=enc.expand(len(hy),-1,-1)
            return torch.log_softmax(s.m(encoder_outputs=BaseModelOutput(last_hidden_state=e),decoder_input_ids=torch.tensor(hy,device=D),use_cache=False).logits[:,-1].float(),-1)
        for q in range(len(g)):
            pre.append(s.sen[q]); l=dec([pre])[0]+s.st; v,ix=l.topk(W); hyp=[(a,) for a in ix.tolist()]; sc=v; fin=[]
            for step in range(4):
                l=dec([pre+list(h_) for h_ in hyp]); e=(sc+l[:,s.sen[q+1]]).tolist(); fin+=list(zip(hyp,e))
                if step==3: break
                z=(sc[:,None]+l+s.co).flatten(); v,ix=z.topk(W); c=(ix%l.shape[1]).tolist(); rl=(ix//l.shape[1]).tolist(); hyp=[hyp[a]+(b_,) for a,b_ in zip(rl,c)]; sc=v
            fin=sorted([f for f in fin if f[1]>-60],key=lambda z:-z[1])[:s.K]; C.append(fin); pre+=list(fin[0][0])
        torch.cuda.synchronize(); dt=(time.perf_counter()-t0)*1e3
        return dict(record(C,truth),ms=dt,ntok=len(ids))

RES={}
def evaluate(m,name,wpp,N,k=1,limit=None):
    R=[]; todo=[(i,x) for i,x in enumerate(items) if limit is None or i%150<limit]
    for i,x in todo[:2]: m.run(x,gaps(x,wpp,0),N)
    for i,x in todo:
        for j in picks(x,i,wpp,k):
            r=m.run(x,gaps(x,wpp,j),N)
            if r: R.append(dict(r,item=i,src=x["src"],pk=j))
    RES[f"{name}|{wpp}|{N}"]=R; json.dump({a:[{**r,"rank":None if r["rank"]==INF else r["rank"]} for r in b] for a,b in RES.items()},open("/content/res.json","w"))
    show(name,wpp,N)
def show(name,wpp,N):
    R=RES[f"{name}|{wpp}|{N}"]
    for s in("agent","free","support","ALL"):
        z=[r for r in R if s in(r["src"],"ALL")]
        if not z: continue
        n=sum(r["n"] for r in z); f=lambda M:np.mean([r["rank"]<=M for r in z])
        print(f"{name:28s} w={wpp:2d} N={N:2d} {s:8s} n={len(z):4d} top1={sum(r['t1'] for r in z)/n:.3f} top5={sum(r['t5'] for r in z)/n:.3f} in100={sum(r['all'] for r in z)/n:.3f} | p(1e3)={f(1e3):.3f} p(1e5)={f(1e5):.3f} p(1e6)={f(1e6):.3f} | T_LM med={np.median([r['ms'] for r in z]):.0f}ms p90={np.percentile([r['ms'] for r in z],90):.0f} tok={np.mean([r['ntok'] for r in z]):.0f}",flush=True)
def free(): gc.collect(); torch.cuda.empty_cache()
print("lib ok",len(items))
