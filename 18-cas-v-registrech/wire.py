"""Post-plan test. Wall time from a known ID sequence to the first new output."""
import json, random, statistics, sys, time
from link18 import RESULTS,Chip,ensure,packed
from handoff import wipe

def measure(chip,ids,method):
    # All start with poisoned state and a ready model. Reset outside the timer.
    chip.call(21,2,expect=0)
    begin=time.perf_counter_ns()
    if method=="steps":
        for v in ids[:-1]:
            chip.call(13,v,0,expect=0)
    else:
        chip.replay(ids[:-1],0 if method=="packed" else 9)
    first=chip.burst(ids[-1],1)[0]
    elapsed=time.perf_counter_ns()-begin
    diff=chip.call(21,1,expect=0)["result"]
    return dict(method=method,elapsed_ns=elapsed,diff=diff,token=first[0],last_step=first)

def main(path,src):
    h=json.loads(src.read_text())["relay"]
    ids=h["prompt"]+h["emitted"]
    ensure(len(ids)==129 and packed(ids[:-1]).hex()==h["history"],"incorrect trial")
    chip=Chip()
    chip.ready()
    ensure(chip.call(23,0,1,1)["result"]>0,"calibrate first with benchmark.py")
    rng=random.Random(180129)
    methods=["steps","packed","auto"]
    rows=[]
    try:
        wipe(chip)
        chip.replay(ids[:-1],0)
        ref=chip.call(13,ids[-1],1,expect=h["stream"][0][0])["result"]
        chip.call(21,0,expect=0)
        for rep in range(-1,9):
            order=methods.copy()
            rng.shuffle(order)
            for i,method in enumerate(order):
                r=measure(chip,ids,method)
                ensure(r["token"]==ref,"first token")
                rows.append(dict(rep=rep,order=i,**r))
        path.write_text(json.dumps({"ids":ids,"rows":rows},indent=2)+"\n")
        for m in methods:
            a=[r["elapsed_ns"]/1e6 for r in rows if r["rep"]>=0 and r["method"]==m]
            print(m,len(a),min(a),statistics.median(a),max(a),"ms")
    finally:
        wipe(chip)
        chip.ready()

if __name__=="__main__":
    path=RESULTS/sys.argv[1]
    ensure(not path.exists(),"choose a new path")
    main(path,RESULTS/sys.argv[2])
