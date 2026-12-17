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
    tok=AutoTokenizer.from_pretrained("google-t5/t5-base"); mod=AutoModelForSeq2SeqLM.from_pretrained(mid).to(dev).eval()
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
# ---- history test: multi-turn conversations, targets are messages 11+ ----
C=[]
C.append("""Hi Atlas, the Kestrel server is slow again and users are complaining about the search page.
I see it too. The memory on Kestrel is almost full, and the search index is using most of it.
Was there a change recently? It worked fine last week.
Yes, Marta deployed a new version of the indexer on Monday. It keeps the whole index in memory instead of reading it from disk.
Can we go back to the old version without losing data?
We can, because the index format did not change. A rollback would take a few minutes and the search page would be offline during that time.
Please ask Marta before you do anything. She may know a better way.
Marta says there is a setting that limits the memory of the indexer. She forgot to enable it for Kestrel.
Good, then let us try that first and keep the rollback as a backup plan.
I enabled the memory limit and restarted the indexer. The search page is responding normally again.
Great news. Please keep an eye on Kestrel tonight and tell Marta that the setting solved the problem.
I told Marta about the result. She will add the memory limit to the default settings of the indexer, so that new servers do not have the same problem as Kestrel.
Did the users notice any problem while the indexer was restarting, or was the search page available the whole time?
The search page was offline for less than a minute. Two users reported an error, and I explained to them that the indexer on Kestrel had to be restarted.
Thank you. Please write a short report about the memory problem and send it to Marta and the support team before the weekly meeting.""")
C.append("""Hello, this is the buyer agent for Norvik Furniture. We are looking for oak panels for our new line of tables.
Hello, this is the sales agent of Baltic Timber. We have oak panels in two qualities, standard and premium.
What is the difference between standard and premium?
The premium panels have no visible knots and are dried for a longer time, so they bend less. The standard panels are cheaper but may have small knots.
Our customers see the surface of the tables, so we need panels without knots.
Then I recommend the premium panels. We can also cut them to the size that you need.
That would help us a lot. How long does cutting take?
Cutting adds about one week to the delivery. Without cutting we can ship from our warehouse in Riga right away.
One more week is fine for Norvik. Can you send us a sample first?
Of course. I will ask the warehouse in Riga to send a sample of the premium oak panels today.
Perfect. When the sample arrives, our designer Henrik will check the colour and the surface.
The sample of the premium oak panels left our warehouse in Riga this morning. Henrik should receive it within a few days, and the delivery note contains the details about the drying process.
Henrik received the sample and he is very happy with the surface. The colour is slightly darker than he expected, but it fits the new line of tables.
I am glad that Henrik likes the panels. The colour of oak becomes a little lighter when it is treated with oil, so the finished tables should look closer to what he expected.
That is good to know. Norvik would like to order the premium panels, cut to size, and we accept the additional week for cutting. Please send the contract to me and Henrik.""")
C.append("""Rescue drone Falcon is ready for takeoff. What is the search area?
Falcon, please search the forest on the west side of Lake Arden. Two hikers have been missing since yesterday evening.
Understood. I will start at the shore of Lake Arden and fly along the hiking trail.
The hikers are wearing red jackets. Their last message came from a cabin near the trail.
I can see the cabin now. The door is open but there is nobody inside. There are footprints that lead to the north.
Follow the footprints as far as you can. The ground team with Captain Osei is on its way to the cabin.
The footprints end at a small river. The bridge over the river is broken.
The hikers may have tried to cross the river at another place. Please check both sides.
I found a red jacket on a rock, close to the river. I do not see any people yet.
Good work, Falcon. Mark the position of the jacket and send it to Captain Osei.
The position was sent. My battery is low, so I can search for a short time before I have to return.
Captain Osei and the ground team have reached the cabin. They will follow the footprints to the river and continue the search near the red jacket while you return to change the battery.
I see smoke on the other side of the river, not far from the broken bridge. It could be a campfire, and there are two people next to it. One of them is waving at me.
That must be the missing hikers. Please stay above them as long as your battery allows, so that Captain Osei can see where they are. The ground team will look for a safe place to cross the river.
My battery is almost empty and I have to return now. The hikers are sitting next to the campfire and they do not seem to be injured. The ground team is very close to the broken bridge.""")
C.append("""I need help with the literature review for my thesis about coral reefs.
Sure. Which part of the topic are you most interested in?
I want to focus on coral bleaching and how reefs recover after a heat wave.
Then we should start with the studies of Professor Lindqvist. Her group has observed the same reefs for many years.
I know her name but I have not read her papers. What did her group find?
They found that reefs recover faster when there are many fish that eat algae. Without these fish, the algae cover the coral and it cannot grow back.
That is interesting. Are there studies that disagree with Lindqvist?
Yes, a group led by Tanaka says that the water temperature in the following years is more important than the fish.
So one side says fish and the other side says temperature. Could both be right?
Possibly. The reefs that Tanaka studied are in shallow water, where the temperature changes more. The reefs of Lindqvist are deeper.
That could be a good research question for my thesis. I could compare shallow and deep reefs.
I think that is a strong research question. You could use the data of Lindqvist for the deep reefs and the data of Tanaka for the shallow reefs, because both groups share their data with other researchers.
Do you think the data can be compared? The two groups may have used different methods to measure how fast the coral grows back after bleaching.
That is an important point. Lindqvist measures the area that is covered by living coral, while Tanaka counts new coral colonies. You would need to explain in your thesis how you compare the two methods.
Then I will write to both groups and ask about their methods. Please prepare a list of the papers by Lindqvist and Tanaka that describe how they measure the recovery of the reefs.""")
C.append("""Good morning. The irrigation system on the Belmont farm did not start last night.
Good morning. I checked the controller. It received the schedule, but the main valve did not open.
Is the valve broken or is it an electrical problem?
The valve reports low voltage, so I think the cable between the pump house and the valve is damaged.
Our technician Ruben can look at it, but he is at another farm until noon.
The tomatoes can wait until the afternoon, but the lettuce needs water soon because the soil is already dry.
Can we water the lettuce in another way?
Yes, the backup pump can supply the lettuce field directly. It does not need the main valve.
Please start the backup pump for the lettuce, then.
The backup pump is running. The soil sensors in the lettuce field show that the water is arriving.
Thank you. I will tell Ruben to check the cable near the pump house first.
Ruben has arrived at the Belmont farm. I sent him the location of the cable and the readings of the main valve, so he can start at the pump house without losing time.
Ruben found the problem. An animal had damaged the cable between the pump house and the main valve. He replaced the damaged part and wants you to test the valve now.
The test was successful. The main valve opens and closes normally, and the voltage is stable again. I will stop the backup pump and water the tomatoes with the normal irrigation schedule this evening.
Excellent. Please check the soil sensors in the lettuce field again tomorrow morning, and ask Ruben to protect the new cable so that animals cannot damage it again.""")
C.append("""Welcome to the travel desk. How can I help you with your trip?
I am planning a trip to Porto for our team. We want to visit our partner company Solmar.
How many days would you like to stay in Porto?
Three days should be enough. Solmar wants to show us their new factory on the second day.
The factory of Solmar is outside the city. I suggest that you rent a van for that day.
Good idea. Can one of us drive it, or do we need a driver?
I recommend a driver, because parking near the factory is difficult. I can book one through the hotel.
Which hotel do you suggest?
The Ribeira hotel is close to the river and has a meeting room that you can use in the evening.
That sounds nice. Our manager Elif needs a quiet room, because she has calls at night.
I will ask the Ribeira hotel for a quiet room for Elif, on the side that does not face the river.
The Ribeira hotel confirmed the rooms for your team. Elif will have a quiet room on the top floor, and the meeting room is reserved for you every evening during your stay in Porto.
Wonderful. Did you also find a driver for the visit to the factory? Solmar asked us to arrive in the morning, before the tour of the factory begins.
Yes, the hotel arranged a van with a driver. He will wait in front of the Ribeira hotel after breakfast and bring the whole team to the factory of Solmar. He will also drive you back to Porto after the tour.
Thank you for your help. Please send the travel plan to Elif and the rest of the team, and include the address of the factory and the phone number of the driver.""")
conv=[[l.strip() for l in c.split("\n") if l.strip()] for c in C]
HS=(0,1,3,10); norm=lambda w: re.sub(r"\W","",w).lower()
ht=[]
for c in conv:
    for ti in range(11,len(c)):
        w=c[ti].split()
        for n in (4,8):
            npk=math.ceil(len(w)/n)
            for off in range(npk): ht.append(dict(c=c,ti=ti,w=w,lost=list(range(off,len(w),npk)),n=n))
print("H conversations",len(conv),"targets",sum(len(c)-11 for c in conv),"trials",len(ht),"mean target words",round(st.mean(len(c[t].split()) for c in conv for t in range(11,len(c))),1),flush=True)
for h in HS: print("H mean history words",h,round(st.mean(sum(len(x.split()) for x in c[t-h:t]) for c in conv for t in range(11,len(c))),1),flush=True)
def hist(mid):
    tok=AutoTokenizer.from_pretrained(mid); mod=AutoModelForMaskedLM.from_pretrained(mid).to(dev).eval()
    enc=lambda s: tok(s,add_special_tokens=False)["input_ids"]
    def run(t,h):
        spk="AB"; ids=[tok.cls_token_id]
        for j in range(t["ti"]-h,t["ti"]): ids+=enc(spk[j%2]+": "+t["c"][j]+"\n")
        ids+=enc(spk[t["ti"]%2]+":"); pos=[];truth=[];L=set(t["lost"])
        for i,w in enumerate(t["w"]):
            e=enc(" "+w)
            if i in L: pos+=range(len(ids),len(ids)+len(e)); truth.append(e); ids+=[tok.mask_token_id]*len(e)
            else: ids+=e
        ids.append(tok.sep_token_id); sync(); t0=time.perf_counter()
        with torch.no_grad():
            x=torch.tensor([ids],device=dev); lp=mod(input_ids=x,attention_mask=torch.ones_like(x)).logits[0][pos].float().log_softmax(-1)
            v,ix=lp.topk(TOPK); v=v.cpu().tolist(); ix=ix.cpu().tolist()
        ms=(time.perf_counter()-t0)*1e3
        seen={norm(w) for j in range(t["ti"]-10,t["ti"]) for w in t["c"][j].split()}; rest={norm(w) for i,w in enumerate(t["w"]) if i not in L}
        k=0;tgt=0.;found=True;lists=[];g=[]
        for i,e in zip(t["lost"],truth):
            good5=True;good1=True
            for te in e:
                r=ix[k].index(te) if te in ix[k] else 999
                if r<999: tgt+=v[k][r]
                else: found=False
                good5&=r<5; good1&=r<1; lists.append(v[k]); k+=1
            nw=norm(t["w"][i]); g.append((good1,good5,nw in seen and nw not in rest and len(nw)>4))
        return dict(ms=ms,ok=bool(found and combos_before(lists,tgt)<CAP),g=g,tok=len(ids))
    for t in ht[:3]: run(t,10)
    for n in (4,8):
        T=[t for t in ht if t["n"]==n]; base=None
        for h in HS:
            r=[run(t,h) for t in T]; ok=[x["ok"] for x in r]; base=base or ok
            G=[y for x in r for y in x["g"]]; S=[y for y in G if y[2]]
            print("H",json.dumps(dict(model=mid.split("/")[-1],n=n,hist=h,trials=len(T),pkt=round(100*st.mean(ok),1),gained=sum(a and not b for a,b in zip(ok,base)),lost=sum(b and not a for a,b in zip(ok,base)),word1=round(100*st.mean(y[0] for y in G),1),word5=round(100*st.mean(y[1] for y in G),1),repeated_words=len(S),repeated_word5=round(100*st.mean(y[1] for y in S),1),tokens=round(st.mean(x["tok"] for x in r)),ms=round(st.median(x["ms"] for x in r),1))),flush=True)
    del mod; gc.collect(); torch.cuda.empty_cache()
torch.manual_seed(476)
for j in (lambda:hist("answerdotai/ModernBERT-base"),lambda:hist("answerdotai/ModernBERT-large"),lambda:t5("google/t5-v1_1-base")):
    t0=time.time()
    try: j()
    except Exception as e: print("FAILED",type(e).__name__,str(e)[:400],flush=True)
    print("job seconds",round(time.time()-t0),flush=True)
print("DONE",flush=True)
