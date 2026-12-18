# Experiment 3: message-level numbers from the raw results (data/deney_3/deney_3.json). Runs locally, no GPU.
import json, numpy as np
D = json.load(open("../../../data/deney_3/deney_3.json"))
print("size | channel | P(hit) | completed without retransmission: TCP-style / CART | NACKed packets per message: TCP-style / CART | packets (frames) per message | bytes per message")
for S in (8, 16, 24, 36):
    for c in ("iid(0.02, 1)", "iid(0.05, 1)", "iid(0.1, 1)", "ge(0.1, 3)"):
        d = D[f"S{S}|H250|{c}"]; R = d["rows"]; hit = len(R) / d["draws"]
        n = np.mean([r["n"] for r in R]); lost = np.mean([r["k"] for r in R]); left = np.mean([r["left"] for r in R])
        done = np.mean([r["left"] == 0 for r in R])
        free = 2 * 158.79   # 2 B per token, mean free tokens per message
        print(f"{S:2d} | {c:12s} | {hit:.3f} | {1-hit:.3f} / {1-hit*(1-done):.3f} | {hit*lost:.2f} / {hit*left:.2f} | {n:.1f} | {n*12+free:.0f}")
