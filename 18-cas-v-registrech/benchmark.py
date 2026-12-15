"""Run preset design comparison. Each row is a request dispatched on the M92p."""
from link18 import *
import statistics as st
LENGTHS=[1,2,3,4,5,7,8,9,13,16,31,32,63,64,96,128,136,160,192,224,254]
MODES=[0,1,4,8,9]
def bench(name,repeats):
    folder=RESULTS/name
    folder.mkdir(exist_ok=False)
    c=Chip();c.ready()
    c.sock.settimeout(4.0)
    rng=random.Random(741819)
    cal=c.tune()
    print("Calibration",cal,flush=True)
    (folder/"tune.json").write_text(json.dumps(cal,indent=2)+"\n")
    # Known text followed by independent random tokens. No calibration tokens reused by design.
    g=json.loads((UP/"golden_eval.json").read_text())
    text=g[1]["prompt_ids"]+g[1]["gen_ids"]+g[3]["prompt_ids"]+g[3]["gen_ids"]
    base=text[:64]
    c.replay(base,0)
    c.call(21,0,expect=0)
    control=base[:]
    control[11]^=1
    c.call(21,2,expect=0);c.replay(control,9)
    diff=c.call(21,1)["result"]
    ensure(diff>0,"negative control failed")
    print("Negative control",diff,flush=True)
    (folder/"negative.json").write_text(json.dumps({"position":11,"n":64,"mask":1,"different_bytes":diff})+"\n")
    for mode in MODES:
        c.call(21,2,expect=0);c.replay(base,mode)
        c.call(21,1,expect=0)
    rows=[]
    with (folder/"pairs.jsonl").open("x") as f:
        for i in range(repeats):
            order=LENGTHS.copy();rng.shuffle(order)
            for n in order:
                ids=(text[:n] if i%2==0 else [rng.randrange(2048) for _ in range(n)])
                ensure(unpacked(packed(ids),n)==ids,"token encoding")
                c.call(21,3,expect=0);c.replay(ids,0);c.call(21,0,expect=0)
                modes=MODES.copy();rng.shuffle(modes)
                for j,mode in enumerate(modes):
                    c.call(21,2,expect=0)
                    r=c.replay(ids,mode)
                    bad=c.call(21,1)["result"]
                    plan=c.plan()
                    if mode!=0:ensure(n<=sum(k*t for k,t in zip((1,4,8),plan)),"block schedule")
                    record=dict(rep=i,n=n,mode=mode,order=j,source="text" if i%2==0 else "random",data=packed(ids).hex(),diff=bad,blocks=plan,**r)
                    f.write(json.dumps(record,separators=(",",":"))+"\n");f.flush()
                    ensure(not bad,record)
                    rows.append(record)
            print("Rep",i,"calls",len(rows),"KV bytes matched",sum(r["n"] for r in rows)*6144,flush=True)
    c.call(21,3,expect=0);c.ready()
    for n in LENGTHS:
        med=[round(st.median(r["cpu_us"] for r in rows if r["mode"]==m and r["n"]==n)) for m in MODES]
        print(n,*med,round(med[0]/med[-1],2),next(r["blocks"] for r in rows if r["mode"]==9 and r["n"]==n))
if __name__=="__main__":
    bench(sys.argv[1],int(sys.argv[2]))
