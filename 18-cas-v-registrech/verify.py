"""Audit the recorded hardware run offline. Use --host for another local inference."""
import csv
import hashlib
import io
import json
import math
import random
from statistics import median
import sys
import zlib
from pathlib import Path
from benchmark import LENGTHS, MODES
from continue18 import decode, encode
from handoff import host
from link18 import MODEL, CRC, UP, RESULTS, packed, unpacked, ensure

W=(1,4,8)
G=json.loads((UP/"golden_eval.json").read_text())

def load(name):
    return json.loads((RESULTS/name).read_text())

def checksum(manifest):
    for line in Path(manifest).read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        ensure(hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest,path)

def schedule(n,ticks):
    # Independent shortest-path solution. Compare counts to the chip's OP25 reply.
    paths={n:(0,())}
    for p in reversed(range(n)):
        b=min(p,192)
        choices=[]
        for w in W:
            for k in range(1,min(n-p,w)+1):
                edge=sum(a*ticks[str(anchor)][str(w)][k-1] for a,anchor in ((192-b,0),(b,192)))
                cost,rest=paths[p+k]
                choices.append((edge+cost,(w,)+rest))
        paths[p]=min(choices,key=lambda item:item[0])
    return [paths[0][1].count(w) for w in W]

def pairs():
    cal=load("run1/tune.json")
    negative=load("run1/negative.json")
    ensure(0<negative["different_bytes"]<=6144*(negative["n"]-negative["position"]),"negative control")
    rows=[json.loads(s) for s in (RESULTS/"run1/pairs.jsonl").read_text().splitlines()]
    index={(r["rep"],r["n"],r["mode"]):r for r in rows}
    ensure(len(rows)==len(index)==7*len(LENGTHS)*len(MODES),"count or duplicate")
    plan={n:schedule(n,cal["ticks"]) for n in LENGTHS}
    corpus=sum((G[i]["prompt_ids"]+G[i]["gen_ids"] for i in (1,3)),[])
    rng=random.Random(741819)
    for rep in range(7):
        order=LENGTHS.copy()
        rng.shuffle(order)
        for n in order:
            ids=corpus[:n] if rep%2==0 else [rng.randrange(2048) for _ in range(n)]
            modes=MODES.copy()
            rng.shuffle(modes)
            for i,m in enumerate(modes):
                r=index[rep,n,m]
                ensure((r["order"],r["result"],r["diff"])==(i,n,0),("pair",rep,n,m))
                ensure(r["source"]==("text" if rep%2==0 else "random"),"source")
                ensure(unpacked(bytes.fromhex(r["data"]),n)==ids,("history",rep,n,m))
                blocks=plan[n] if m==9 else [(n+w-1)//w if m==w else 0 for w in W]
                ensure(blocks==r["blocks"],("plan",n,m,blocks,r["blocks"]))
                ensure(r["rtt_us"]>=r["cpu_us"]>0 and abs(r["cycles"]/2900-r["cpu_us"])<0.0011,"TSC")
    measurements=[]
    for n in LENGTHS:
        def values(m,key):
            return [index[i,n,m][key] for i in range(7)]
        def ratio(key):
            a,b=values(0,key),values(9,key)
            return median(u/v for u,v in zip(a,b)) if min(b)>0 else None
        med={m:median(values(m,"cpu_us")) for m in MODES}
        best=min(med[m] for m in MODES[:-1])
        measurements.append(dict(n=n,**{f"us_{m}":t for m,t in med.items()},
             us_best_fixed=best,auto_vs_best=med[9]/best,cpu_speedup=ratio("cpu_us"),
             rtt0_us=median(values(0,"rtt_us")),rtt9_us=median(values(9,"rtt_us")),
             rtt_speedup=ratio("rtt_us"),pkg0_uj=median(values(0,"pkg_uj")),
             pkg9_uj=median(values(9,"pkg_uj")),pkg_ratio=ratio("pkg_uj") if n>=64 else None,
             blocks1=plan[n][0],blocks4=plan[n][1],blocks8=plan[n][2]))
    total_auto=math.fsum(x["us_9"] for x in measurements)
    total_best=math.fsum(x["us_best_fixed"] for x in measurements)
    large=[x for x in measurements if x["n"]>=64]
    s=[x["cpu_speedup"] for x in large]
    e=[x["pkg_ratio"] for x in large]
    info=dict(calls=len(rows),bytes_compared=sum(r["n"]*6144 for r in rows),
              differing_bytes=sum(r["diff"] for r in rows),control=negative,
              H1=min(s)>1.5,paired_cpu_speedup_range=[min(s),max(s)],
              H2=total_auto/total_best<1.10,sum_auto_us=total_auto,sum_best_fixed_us=total_best,
              H2_ratio=total_auto/total_best,H3=min(e)>1,paired_package_ratio_range=[min(e),max(e)],
              calibration=cal["cost"],slower_than_best=[r["n"] for r in measurements if r["auto_vs_best"]>1])
    return info,measurements

def streams():
    out=[]
    for group in (load("original.json")["rows"],load("rebooted.json")):
        ensure([r["gen_ids"] for r in group]==[g["gen_ids"] for g in G],"reference generation")
        count=sum(len(r["gen_ids"]) for r in group)
        ensure(count==593,"reference count")
        out.append(count/math.fsum(r["wall_s"] for r in group))
    return dict(reference_ids=count,original_tok_s=out[0],new_tok_s=out[1],relative_change=out[1]/out[0]-1)

def relay(local):
    h=load("handoff.json")
    ensure(len(h["golden"])==5,"split count")
    for i,r in enumerate(h["golden"]+[h["relay"]]):
        start=r["prompt"]+r["emitted"]
        n=len(start)-1
        ensure((r["n"],r["pending"],r["model_kv_bytes"])==(n,start[-1],n*6144),"cut")
        ensure(r["history"]==packed(start[:-1]).hex() and r["replay"]["result"]==n,"replay")
        ensure(r["request_bytes"]==len(packed(start[:-1]))+48 and r["response_bytes_through_first_token"]==96,"bytes")
        middle=[t[0] for t in r["stream"]]
        ids=r["emitted"]+middle+r["returned"]
        ensure(r["continuous"]==ids,"cross-platform decoding")
        if i<len(G):
            ensure(r["prompt"]==G[i]["prompt_ids"] and ids==G[i]["gen_ids"],"split reference")
        else:
            ensure(len(ids)==175 and ids[-1]==1 and 1 not in ids[:-1],"complete original story")
        for a,b in (("source_crc","recovered_crc"),("device_end_crc","host_end_crc")):
            ensure(len(r[a])==12 and r[a]==r[b],"CRC at handoff")
        if local:
            ensure(host(r["prompt"],len(ids))[0]==ids,"continuous host run")
            for end,key in ((len(r["emitted"]),"source_crc"),(len(ids)-len(r["returned"]),"device_end_crc")):
                ensure(host(r["prompt"],end)[1]==r[key],"host CRC")
    files=[]
    for name,length in zip(("1-mac","2-lenovo","3-mac"),(129,172,195)):
        data=(RESULTS/"story"/(name+".e18")).read_bytes()
        segment=(r["prompt"]+ids)[:length]
        ensure(decode(data)==segment and encode(segment)==data,"file continuation")
        files.append(len(data))
    return dict(golden_device_ids=sum(len(x["stream"]) for x in h["golden"]),crc_pairs=12*2*6,
                story_split=[len(r["emitted"]),len(middle),len(r["returned"])],file_bytes=files)

def wire():
    wire=load("wire.json")
    story=load("handoff.json")["relay"]
    ensure(wire["ids"]==story["prompt"]+story["emitted"],"wire prompt")
    rows=wire["rows"]
    lookup={(r["rep"],r["method"]):r for r in rows}
    ensure(len(lookup)==len(rows)==30,"wire repeats")
    methods=["steps","packed","auto"]
    for rep in range(-1,9):
        ensure(sorted(lookup[rep,m]["order"] for m in methods)==[0,1,2],"wire order")
    for r in rows:
        ensure(r["diff"]==0 and r["token"]==r["last_step"][0]==story["stream"][0][0],"first token")
    return {m:median(lookup[i,m]["elapsed_ns"] for i in range(9))/1e6 for m in methods}

def coverage():
    ticks=load("coverage/ticks.json")
    ensure(ticks==load("run1/tune.json")["ticks"],"unchanged calibration")
    rows=[json.loads(line) for line in (RESULTS/"coverage/lengths.jsonl").read_text().splitlines()]
    rng=random.Random(243255)
    order=list(range(1,256))
    rng.shuffle(order)
    ensure([r["n"] for r in rows]==order,"length coverage")
    total=0
    for r in rows:
        n=r["n"]
        ensure(unpacked(bytes.fromhex(r["data"]),n)==[rng.randrange(2048) for _ in range(n)],"new inputs")
        modes=[4,9]
        rng.shuffle(modes)
        ensure([c["mode"] for c in r["checks"]]==modes,"modes")
        for c in r["checks"]:
            plan=[0,(n+3)//4,0] if c["mode"]==4 else schedule(n,ticks)
            ensure((c["diff"],c["result"],c["blocks"])==(0,n,plan),("coverage",n))
            total+=6144*n
    return dict(lengths=len(rows),additional_bytes=total)

def main():
    checksum("PLAN.sha256")
    checksum("upstream.sha256")
    model=MODEL.read_bytes()
    ensure(int.from_bytes(model[48:52],"little")==zlib.crc32(model[64:])==CRC,"model payload")
    digest=(RESULTS/"boot.txt").read_text().split()[-1]
    ensure(hashlib.sha256(Path("build/time18.pxe").read_bytes()).hexdigest()==digest,"image")
    metrics,measurements=pairs()
    metrics.update(streams(),**relay("--host" in sys.argv),first_token_ms=wire(),coverage=coverage())
    csvbuffer=io.StringIO()
    writer=csv.DictWriter(csvbuffer,fieldnames=measurements[0].keys(),lineterminator="\n")
    writer.writeheader()
    writer.writerows(measurements)
    output=json.dumps(metrics,indent=2,allow_nan=False)+"\n"
    for path,content in (("metrics.json",output),("measurements.csv",csvbuffer.getvalue())):
        dest=RESULTS/path
        if "--write" in sys.argv: dest.write_text(content)
        else: ensure(dest.read_text()==content,path)
    print(output)

if __name__=="__main__":
    main()
