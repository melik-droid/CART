import json, random, re, tarfile, subprocess, sys
from collections import defaultdict
import torch, transformers
from huggingface_hub import hf_hub_download, list_repo_files
print("torch",torch.__version__,"transformers",transformers.__version__,torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu")
rng=random.Random(476)
norm=lambda s:" ".join(re.sub(r"\{\{(.*?)\}\}",lambda m:"{{"+m.group(1).replace(" ","_")+"}}",s).split())
ok=lambda s:100<=len(s.split())<=200 and s.isascii() and "```" not in s
items=[]
# 1) agent-agent role play (CAMEL)
fs=list_repo_files("camel-ai/ai_society",repo_type="dataset"); print(fs)
p=hf_hub_download("camel-ai/ai_society",[f for f in fs if "chat" in f and f.endswith(".gz")][0],repo_type="dataset")
pool=[]
with tarfile.open(p) as t:
    for i,m in enumerate(t):
        if not m.isfile() or not m.name.endswith(".json") or rng.random()>.15: continue
        d=json.load(t.extractfile(m)); msgs=[]
        k=1
        while f"message_{k}" in d: msgs.append(norm(d[f"message_{k}"]["content"])); k+=1
        c=[j for j in range(10,len(msgs)) if ok(msgs[j])]
        if c: j=rng.choice(c); pool.append(dict(src="agent",hist=msgs[max(0,j-10):j],text=msgs[j]))
        if len(pool)>=1500: break
print("agent pool",len(pool)); items+=rng.sample(pool,min(150,len(pool)))
# 2) free human conversation (OASST1)
from datasets import load_dataset
ds=load_dataset("OpenAssistant/oasst1",split="train+validation")
by={r["message_id"]:r for r in ds}; pool=[]; seen=set()
for r in ds:
    if r["lang"]!="en" or not r["parent_id"] or r["message_tree_id"] in seen: continue
    t=norm(r["text"])
    if not ok(t): continue
    h=[];q=r["parent_id"]
    while q and q in by: h.append(norm(by[q]["text"])); q=by[q]["parent_id"]
    if len(h)<3: continue
    seen.add(r["message_tree_id"]); pool.append(dict(src="free",hist=h[::-1][-10:],text=t))
print("free pool",len(pool)); items+=rng.sample(pool,min(150,len(pool)))
# 3) customer support (Bitext): history is only the customer's question
ds=load_dataset("bitext/Bitext-customer-support-llm-chatbot-training-dataset",split="train")
pool=[dict(src="support",hist=[norm(r["instruction"])],text=norm(r["response"])) for r in ds]
pool=[x for x in pool if ok(x["text"])]
print("support pool",len(pool)); items+=rng.sample(pool,min(150,len(pool)))
EX=re.compile(r"\d|https?:|www\.|@|[{}<>_\\/$%#=]|^[A-Z]{2,}\W*$")
for x in items:
    x["words"]=x["text"].split(); x["exact"]=[bool(EX.search(w)) for w in x["words"]]
for s in("agent","free","support"):
    z=[x for x in items if x["src"]==s]; n=sum(len(x["words"]) for x in z)
    print(s,"n",len(z),"words/msg",n/len(z),"bytes/msg",sum(len(x["text"]) for x in z)/len(z),"exact share",round(sum(sum(x["exact"]) for x in z)/n,3),"hist",sum(len(x["hist"]) for x in z)/len(z))
    print("  EX:",z[0]["text"][:300])
json.dump(items,open("/content/items.json","w"))
