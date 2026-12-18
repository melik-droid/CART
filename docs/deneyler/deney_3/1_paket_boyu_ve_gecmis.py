# Experiment 3 (B1c): packet size in tokens and history budget, with token interleaving and wide send order.
# Throwaway experiment code. Runs on a Colab T4 with /content/items.json (data/deney_2/items.json).
import json, math, random, time, zlib, numpy as np, torch
from transformers import AutoTokenizer, AutoModelForMaskedLM

D = "cuda"; torch.set_grad_enabled(False); INF = float("inf"); CAP = 3000
items = json.load(open("/content/items.json"))
NAME = "answerdotai/ModernBERT-large"
tok = AutoTokenizer.from_pretrained(NAME)
M = AutoModelForMaskedLM.from_pretrained(NAME, dtype=torch.float16).to(D).eval()
print("gpu", torch.cuda.get_device_name(0), "items", len(items), flush=True)

# candidates: any printable, non-special token
V = M.config.vocab_size; sp = set(tok.all_special_ids); ANY = torch.full((V,), -1e4)
for i, t in enumerate(tok.convert_ids_to_tokens(list(range(len(tok))))):
    if t is not None and i not in sp and not t.startswith("[unused") and not t.startswith("<|") and not t.startswith("|||"):
        ANY[i] = 0
ANY = ANY.to(D); CLS, SEP, MASK = tok.cls_token_id, tok.sep_token_id, tok.mask_token_id

def word(w): return list(tok(" " + w, add_special_tokens=False).input_ids)

def prep(x):
    ids, own = [], []
    for i, w in enumerate(x["words"]):
        t = word(w); own += [i] * len(t); ids += t
    free = [p for p, o in enumerate(own) if not x["exact"][o]]   # exact tokens are never predicted
    h = []
    for m in x["hist"]:
        for w in m.split(): h += word(w)
        h.append(SEP)
    return ids, free, h

def wide(n):
    """send order: step coprime with n that keeps 1..4 consecutive sends far apart in the message"""
    if n <= 2: return list(range(n))
    c = lambda a: min(a % n, -a % n)
    s = max((s for s in range(1, n) if math.gcd(s, n) == 1), key=lambda s: (min(c(s * k) for k in (1, 2, 3, 4) if k < n), c(s)))
    return [(i * s) % n for i in range(n)]

def packets(free, S):
    """token interleaving: packet i holds tokens i, i+n, i+2n... ; returned in send order"""
    n = math.ceil(len(free) / S); P = [free[i::n] for i in range(n)]
    return [P[j] for j in wide(n)]

def rank(cands, truth, bin=0.02):
    """number of candidate combinations at least as likely as the true one (inf if truth not listed)"""
    tot = 0.; ds = []
    for c, t in zip(cands, truth):
        lp = c.get(t)
        if lp is None: return INF
        top = max(c.values()); tot += top - lp; ds.append(np.array([top - l for l in c.values()]))
    B = int(tot / bin) + 1; cnt = np.zeros(B + 1); cnt[0] = 1
    for d in ds:
        new = np.zeros_like(cnt)
        for b in (d / bin).astype(int):
            if b <= B: new[b:] += cnt[:len(cnt) - b]
        cnt = new
    return float(cnt.sum())

def run(ids, lost, h):
    room = 8192 - 2 - len(ids); hh = h[-room:] if h else []
    seq = [CLS] + hh + ids + [SEP]; off = 1 + len(hh)
    for p in lost: seq[off + p] = MASK
    torch.cuda.synchronize(); t0 = time.perf_counter(); x = torch.tensor([seq], device=D)
    lo = M(input_ids=x, attention_mask=torch.ones_like(x)).logits[0, torch.tensor([off + p for p in lost], device=D)].float()
    v, ix = (torch.log_softmax(lo, -1) + ANY).topk(100, -1); torch.cuda.synchronize()
    return [dict(zip(a, b)) for a, b in zip(ix.tolist(), v.tolist())], (time.perf_counter() - t0) * 1e3

def recover(ids, h, pk):
    """pk: lost packets. Recovered packets are filled in and the model runs again for the rest (at most 4 passes)."""
    left = list(range(len(pk))); first = None; ms = 0; passes = 0; t_rank = 0
    while left:
        g = sorted(sum((pk[a] for a in left), [])); C, d = run(ids, g, h); ms += d; passes += 1
        t0 = time.perf_counter(); ix = {q: i for i, q in enumerate(g)}
        rk = {a: rank([C[ix[q]] for q in pk[a]], [ids[q] for q in pk[a]]) for a in left}; t_rank += time.perf_counter() - t0
        if first is None: first = [rk[a] for a in range(len(pk))]; ms1 = ms
        new = [a for a in left if rk[a] > CAP]
        if len(new) == len(left) or passes == 4: left = new; break
        left = new
    return dict(first=[None if v == INF else v for v in first], left=len(left), k=len(pk), ms1=ms1, ms=ms, passes=passes, rank_s=t_rank)

PRE = [prep(x) for x in items]
for S in (8, 16, 24, 36):   # sanity: every free token is in exactly one packet
    for ids, free, h in PRE: assert sorted(sum(packets(free, S), [])) == free
    ns = [len(packets(f, S)) for _, f, _ in PRE]
    print(f"S={S} packets/message min={min(ns)} mean={np.mean(ns):.1f} max={max(ns)}", flush=True)
print("tokens/message", np.mean([len(i) for i, _, _ in PRE]), "free", np.mean([len(f) for _, f, _ in PRE]),
      "history tokens", np.mean([len(h) for _, _, h in PRE]), flush=True)

def patterns(cond, n, r):
    """send positions lost; channel conditions are drawn until at least one packet is lost"""
    kind, a = cond
    if kind == "single": return [r.randrange(n)], 1
    if kind == "burst": s = r.randrange(n - a + 1); return list(range(s, s + a)), 1
    q, L = a; draws = 0
    while True:
        draws += 1; lost = []
        bad = r.random() < q
        for j in range(n):
            if kind == "iid": bad = r.random() < q
            if bad: lost.append(j)
            if kind == "ge": bad = (r.random() >= 1 / L) if bad else (r.random() < q / (1 - q) / L)
        if lost: return lost, draws

OUT = {}
def cond(S, Bh, c):
    tag = f"S{S}|H{Bh}|{c[0]}{c[1]}"; r = random.Random(zlib.crc32(tag.encode())); R = []; draws = 0
    for i, (ids, free, h) in enumerate(PRE):
        P = packets(free, S); n = len(P)
        if c[0] == "burst" and n < c[1]: continue
        lost, d = patterns(c, n, r); draws += d
        z = recover(ids, h[-Bh:] if Bh else [], [P[j] for j in lost])
        R.append(dict(z, item=i, src=items[i]["src"], n=n))
    OUT[tag] = dict(rows=R, draws=draws); json.dump(OUT, open("/content/deney_3.json", "w"))
    ok = lambda v, cap: v is not None and v <= cap; k = sum(x["k"] for x in R)
    p = lambda cap: sum(ok(v, cap) for x in R for v in x["first"]) / k
    print(f"{tag:22s} n={len(R)} P(hit)={len(R)/draws:.3f} lost/hit={k/len(R):.2f} | packet p1e3={p(1e3):.3f} p3000={p(3000):.3f} "
          f"p1e4={p(1e4):.3f} p1e5={p(1e5):.3f} | all recovered: 1-pass={np.mean([all(ok(v, CAP) for v in x['first']) for x in R]):.3f} "
          f"iterated={np.mean([x['left'] == 0 for x in R]):.3f} | LM med {np.median([x['ms1'] for x in R]):.0f}ms "
          f"rank mean {1e3*np.mean([x['rank_s'] for x in R]):.0f}ms | " +
          " ".join(f"{s}={sum(ok(v, CAP) for x in R if x['src'] == s for v in x['first'])/max(1, sum(x['k'] for x in R if x['src'] == s)):.2f}" for s in ("agent", "free", "support")), flush=True)

run(PRE[0][0], PRE[0][1][:5], PRE[0][2][-250:])   # warm-up
t0 = time.time()
print("== part 1: packet size (history 250 tokens)", flush=True)
for S in (8, 16, 24, 36):
    for c in (("single", 1), ("burst", 2), ("burst", 3), ("burst", 5),
              ("iid", (0.02, 1)), ("iid", (0.05, 1)), ("iid", (0.10, 1)), ("ge", (0.10, 3))):
        cond(S, 250, c)
    print(f"-- elapsed {time.time()-t0:.0f}s", flush=True)
print("== part 2: history budget", flush=True)
for S in (8, 16):
    for Bh in (0, 125, 500):
        for c in (("single", 1), ("burst", 3)): cond(S, Bh, c)
print(f"DONE {time.time()-t0:.0f}s", flush=True)
