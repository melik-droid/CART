# THROWAWAY spike for CART: can a small LM restore the words of one lost packet?
import json, math, random, re, statistics as st, time, bisect, gc
import torch
from transformers import AutoTokenizer, AutoModelForMaskedLM, AutoModelForSeq2SeqLM, AutoModelForCausalLM
DATA = [
("Can you check whether the Istanbul shipment will arrive on time?",
 "I checked the status of the Istanbul shipment with the carrier this morning. The container left the port on schedule, but it is now waiting for customs clearance because one of the documents was missing a signature. I have already contacted the supplier and asked them to send the corrected form as soon as possible. If they reply today, the shipment should still arrive before the end of the week. Otherwise we will need to inform the customer about a short delay."),
("The payment service is slow again. Please investigate and report back.",
 "I looked into the slow responses from the payment service. The database is healthy and the network looks normal, but the service is running out of connections during peak hours. The last release changed the size of the connection pool, and the new value is too small for our current traffic. I recommend that we restore the previous setting first and then run a load test before we change it again. Please let me know if you want me to apply the change now."),
("Find a hotel near the conference venue for the team.",
 "I found three hotels near the conference venue that have enough rooms for the whole team. The first one is the closest, but it does not include breakfast and the reviews mention noise at night. The second one is a short walk away, has good reviews, and offers free cancellation. The third one is cheaper, but the team would need to take a taxi every day. I suggest that we book the second hotel because it gives us the best balance between price and comfort."),
("Summarize the customer feedback about the mobile app.",
 "Most customers are happy with the new version of the mobile app. They like the simple design and say that it is much easier to find their orders. The most common complaint is that the app sometimes closes without warning when they try to upload a photo. Some users also asked for a dark mode and better support for older phones. I think we should fix the upload problem first, because it affects many people and leads to bad reviews in the store."),
("Monitor the temperature sensors in the greenhouse and warn me about problems.",
 "The temperature in the north section of the greenhouse has been rising slowly since noon. The other sections are stable, so I do not think the weather is the main reason. One of the fans stopped working, and the air is not moving as it should. I opened the roof windows to cool the area down and sent a request to the maintenance team. If the temperature keeps rising, the young plants could be damaged, so someone should check the fan this evening."),
("Review the pull request for the login page.",
 "I reviewed the pull request for the login page and left a few comments. The code is clear and the tests cover the most important cases. However, the error message tells the user whether the email address exists, which could help an attacker. I suggest that we show the same message for every failed attempt. There is also a small problem with the layout on narrow screens. Once these two points are fixed, I think the change is ready to be merged."),
("Plan the drone inspection of the pipeline.",
 "The drone inspection of the pipeline can start tomorrow morning if the weather stays clear. The wind is expected to become stronger in the afternoon, so we should finish the northern part of the route first. The battery is enough for one full pass, but not for a second one, so I added a stop at the base station. If the camera detects a possible leak, the drone will hold its position and send the images to you for a decision."),
("Schedule a meeting with the design team about the new product.",
 "I tried to schedule the meeting with the design team for this week, but two of the members are on vacation. Everyone is available next Monday in the afternoon, and the large meeting room is free at that time. I sent an invitation to all members and attached the latest version of the product plan. Please read the document before the meeting and add your questions to the last page. I will prepare a short summary after the meeting and share it with everyone."),
("Compare the two cloud providers for our backup system.",
 "I compared the two cloud providers for our backup system. Both of them offer the level of security that we need, and both can store the data in Europe. The first provider is cheaper for storage, but it charges a high fee when we want to restore the data. The second provider costs a little more every month, but there is no extra fee for recovery. Since we test our backups regularly, the second provider would probably be the better choice in the long run."),
("Is the patient monitoring system ready for the night shift?",
 "The patient monitoring system is ready for the night shift. All devices on the second floor are connected and the alarms were tested this afternoon. One of the monitors lost its connection for a few minutes, but it came back after I restarted it. I will keep watching that device during the night. If it fails again, I will notify the nurse on duty and ask the technical team to replace it. There are no other open problems at the moment."),
("Why did sales go down last month?",
 "Sales went down last month for two main reasons. First, one of our most popular products was out of stock for almost two weeks, and many customers decided to buy from a competitor. Second, we spent less money on advertising than we did in the previous month. The number of visitors to the website was lower, but the share of visitors who bought something did not change. This means that the website itself is working well. I expect sales to recover when the product is available again."),
("Coordinate with the rescue team about the flooded road.",
 "The main road to the village is flooded and cannot be used by normal vehicles. The rescue team is using the old road on the east side, which is longer but still open. They have already moved most of the families to the school building, where there is food and clean water. Two people need medical help, and an ambulance is on its way to them. The rain should stop later tonight, but the water level may continue to rise until the morning."),
("Prepare a study plan for the networking exam.",
 "Here is a simple study plan for the networking exam. Start with the basic concepts, because the later topics depend on them. Spend the first two days on the physical layer and the link layer, and then move on to routing. After that, read the chapter about transport protocols and solve the problems at the end of it. Use the last day to review your notes and to take an old exam under real conditions. Try to sleep well the night before the exam."),
("Negotiate the delivery terms with the supplier agent.",
 "Thank you for your offer. The price is acceptable for us, but the delivery time is too long. Our customer needs the parts before the end of the month, and we cannot accept a later date. If you can deliver half of the order earlier, we are willing to wait for the rest. We would also like to receive a discount if the delivery is late. Please let us know whether these terms are possible for you, and we will send the final order today."),
("Check why the robot stopped in the warehouse.",
 "The robot stopped because its sensor detected an object on the floor. I checked the camera and found an empty box in the middle of the path. The robot is not damaged and its battery is almost full. I asked a worker to remove the box, and the robot will continue its task as soon as the path is clear. Another robot is taking over the urgent orders in the meantime. To avoid this problem in the future, we should keep the area near the shelves clean."),
("Update me on the energy use of the building.",
 "The energy use of the building was lower than expected this week. The main reason is that the heating was turned off during the weekend, when nobody was in the office. The lights on the third floor were still on at night, so I changed the schedule to turn them off automatically. The solar panels produced less power than usual because of the cloudy weather. If we keep the new schedule, we should be able to reduce the cost by the end of the year."),
]
NS=(2,4,8,12); REPS=5; TOPK=50; CAP=100_000
dev="cuda" if torch.cuda.is_available() else "cpu"
print("device",torch.cuda.get_device_name(0) if dev=="cuda" else "cpu",flush=True)
rng=random.Random(476)
trials=[]
for h,m in DATA:
    w=m.split(); ok=[i for i,x in enumerate(w) if not re.search(r"\d",x)]
    for n in NS:
        npk=math.ceil(len(ok)/n)
        for off in rng.sample(range(npk),min(REPS,npk)):
            trials.append(dict(h=h,w=w,lost=ok[off::npk],n=n))
print("messages",len(DATA),"mean words",st.mean(len(m.split()) for _,m in DATA),"trials",len(trials),flush=True)
def sync():
    if dev=="cuda": torch.cuda.synchronize()
def combos_before(lists,target):
    """number of candidate combinations more likely than the truth (capped)"""
    lists=sorted(lists,key=len); n=len(lists); suf=[0]*(n+1)
    for i in range(n-1,-1,-1): suf[i]=suf[i+1]+lists[i][0]
    neg=[-x for x in lists[-1]]; cnt=0
    def rec(i,s):
        nonlocal cnt
        if cnt>=CAP: return
        if i==n-1: cnt+=bisect.bisect_left(neg,-(target-s)); return
        for lp in lists[i]:
            if s+lp+suf[i+1]<=target or cnt>=CAP: break
            rec(i+1,s+lp)
    rec(0,0.0); return cnt
results=[]
def report(name,rows,ms,extra=None):
    for n in NS:
        r=[x for x in rows if x["n"]==n]
        g=[y for x in r for y in x["gaps"]]
        d=dict(model=name,n=n,trials=len(r),real_n=round(st.mean(len(x["gaps"]) for x in r),1),
               word1=round(100*st.mean(y[0] for y in g),1),word5=round(100*st.mean(y[1] for y in g),1),
               pkt1=round(100*st.mean(all(y[0] for y in x["gaps"]) for x in r),1),
               pkt5=round(100*st.mean(all(y[1] for y in x["gaps"]) for x in r),1),
               ms_med=round(st.median(x["ms"] for x in r),1))
        if "search" in r[0]: d["pkt_search"]=round(100*st.mean(x["search"] for x in r),1); d["pkt_single_tok5"]=round(100*st.mean(x["single5"] for x in r),1)
        results.append(d); print("R",json.dumps(d),flush=True)
def masked(mid,history=True,device=None):
    d=device or dev
    tok=AutoTokenizer.from_pretrained(mid); mod=AutoModelForMaskedLM.from_pretrained(mid).to(d).eval()
    enc=lambda s: tok(s,add_special_tokens=False)["input_ids"]
    def run(t):
        ids=[tok.cls_token_id if tok.cls_token_id is not None else tok.bos_token_id]
        if history: ids+=enc("Request: "+t["h"]+"\nReply:")
        pos=[];truth=[];lost=set(t["lost"])
        for i,w in enumerate(t["w"]):
            e=enc((" " if (i or history) else "")+w)
            if i in lost: pos.append(list(range(len(ids),len(ids)+len(e)))); truth.append(e); ids+=[tok.mask_token_id]*len(e)
            else: ids+=e
        ids.append(tok.sep_token_id if tok.sep_token_id is not None else tok.eos_token_id)
        sync(); t0=time.perf_counter()
        with torch.no_grad():
            x=torch.tensor([ids],device=d); lg=mod(input_ids=x,attention_mask=torch.ones_like(x)).logits[0]
            flat=[p for ps in pos for p in ps]; lp=lg[flat].float().log_softmax(-1); v,ix=lp.topk(TOPK)
            v=v.cpu().tolist(); ix=ix.cpu().tolist()
        ms=(time.perf_counter()-t0)*1e3
        k=0;gaps=[];lists=[];tgt=0.;found=True
        for e in truth:
            rk=[]
            for te in e:
                r=ix[k].index(te) if te in ix[k] else 999
                if r<999: tgt+=v[k][r]
                else: found=False
                rk.append(r); lists.append(v[k]); k+=1
            gaps.append((all(r<1 for r in rk),all(r<5 for r in rk),len(e)))
        return dict(n=t["n"],gaps=gaps,ms=ms,search=bool(found and combos_before(lists,tgt)<CAP),single5=all(g[1] and g[2]==1 for g in gaps))
    for t in trials[:5]: run(t)
    rows=[run(t) for t in (trials if device is None else trials[::8])]
    report(mid.split("/")[-1]+("" if history else " (no history)")+("" if device is None else " ["+device+"]"),rows,None)
    del mod; gc.collect(); torch.cuda.empty_cache()
def gap_rows(t,seqs,ms):
    """seqs: list of {gap index: text}, first one = best guess"""
    gaps=[]
    for j,i in enumerate(t["lost"]):
        c=[s.get(j) for s in seqs if s.get(j)]
        best=c[0] if c and seqs[0].get(j) else None
        order=sorted(dict.fromkeys(c),key=lambda x:(x!=best,-c.count(x)))[:5]
        gaps.append((best==t["w"][i],t["w"][i] in order))
    return dict(n=t["n"],gaps=gaps,ms=ms)
def t5(mid):
    tok=AutoTokenizer.from_pretrained(mid); mod=AutoModelForSeq2SeqLM.from_pretrained(mid).to(dev).eval()
    def run(t):
        lost={i:j for j,i in enumerate(t["lost"])}
        s="Request: "+t["h"]+" Reply: "+" ".join(f"<extra_id_{lost[i]}>" if i in lost else w for i,w in enumerate(t["w"]))
        sync(); t0=time.perf_counter()
        with torch.no_grad():
            o=mod.generate(**tok(s,return_tensors="pt").to(dev),num_beams=10,num_return_sequences=10,max_new_tokens=8*len(lost)+8)
        sync(); ms=(time.perf_counter()-t0)*1e3
        seqs=[]
        for q in tok.batch_decode(o,skip_special_tokens=False):
            q=q.replace("<pad>","").replace("</s>","")
            seqs.append({int(a):b.strip() for a,b in re.findall(r"<extra_id_(\d+)>([^<]*)",q)})
        return gap_rows(t,seqs,ms)
    run(trials[0]); report(mid.split("/")[-1],[run(t) for t in trials],None)
    del mod; gc.collect(); torch.cuda.empty_cache()
def gen(mid):
    tok=AutoTokenizer.from_pretrained(mid); mod=AutoModelForCausalLM.from_pretrained(mid).half().to(dev).eval()
    ex_u="Request: How is the weather?\nReply: The weather is [1] today, so take [2] umbrella with you."
    sysm="Each numbered blank in the reply replaces exactly one missing word. Output only the missing words, one per line, as 'number: word'. Keep punctuation that belongs to the word."
    def run(t):
        lost={i:j for j,i in enumerate(t["lost"])}
        u="Request: "+t["h"]+"\nReply: "+" ".join(f"[{lost[i]+1}]" if i in lost else w for i,w in enumerate(t["w"]))
        p=tok.apply_chat_template([dict(role="system",content=sysm),dict(role="user",content=ex_u),dict(role="assistant",content="1: rainy\n2: an"),dict(role="user",content=u)],tokenize=False,add_generation_prompt=True)
        x=tok(p,return_tensors="pt").to(dev); L=x["input_ids"].shape[1]; mx=9*len(lost)+6
        parse=lambda o:[{int(a)-1:b.strip() for a,b in re.findall(r"(\d+):[ \t]*(\S+)",q)} for q in tok.batch_decode(o[:,L:],skip_special_tokens=True)]
        sync(); t0=time.perf_counter()
        with torch.no_grad(): g=mod.generate(**x,do_sample=False,max_new_tokens=mx,pad_token_id=tok.eos_token_id)
        sync(); ms=(time.perf_counter()-t0)*1e3
        with torch.no_grad(): s=mod.generate(**x,do_sample=True,temperature=0.8,top_p=0.95,num_return_sequences=15,max_new_tokens=mx,pad_token_id=tok.eos_token_id)
        return gap_rows(t,parse(g)+parse(s),ms)   # ms = greedy pass only
    run(trials[0]); report(mid.split("/")[-1],[run(t) for t in trials],None)
    del mod; gc.collect(); torch.cuda.empty_cache()
torch.manual_seed(476)
jobs=[lambda:masked("FacebookAI/roberta-base"),lambda:masked("answerdotai/ModernBERT-base"),lambda:masked("answerdotai/ModernBERT-base",history=False),
      lambda:masked("FacebookAI/roberta-large"),lambda:masked("answerdotai/ModernBERT-large"),
      lambda:masked("FacebookAI/roberta-base",device="cpu"),lambda:t5("google/t5-v1_1-base"),lambda:gen("Qwen/Qwen2.5-0.5B-Instruct"),lambda:gen("Qwen/Qwen2.5-1.5B-Instruct")]
for j in jobs:
    t0=time.time()
    try: j()
    except Exception as e: print("FAILED",type(e).__name__,str(e)[:400],flush=True)
    print("job seconds",round(time.time()-t0),flush=True)
print("DONE",flush=True)
