"""Post-plan coverage check for every positive prefix length, without recalibration."""
import json
import random
import sys
from handoff import wipe
from link18 import RESULTS, Chip, ensure, packed

def main(folder):
    folder.mkdir(exist_ok=False)
    chip=Chip()
    chip.ready()
    ticks={str(b*192):{str(w):[chip.call(23,b,w,k)["result"] for k in range(1,w+1)]
                       for w in (1,4,8)} for b in (0,1)}
    ensure(ticks["0"]["1"][0]>0,"calibrate first with benchmark.py")
    (folder/"ticks.json").write_text(json.dumps(ticks,indent=2)+"\n")
    rng=random.Random(243255)
    order=list(range(1,256))
    rng.shuffle(order)
    total=0
    try:
        with (folder/"lengths.jsonl").open("x") as f:
            for i,n in enumerate(order):
                ids=[rng.randrange(2048) for _ in range(n)]
                wipe(chip)
                chip.replay(ids,0)
                chip.call(21,0,expect=0)
                modes=[4,9]
                rng.shuffle(modes)
                row=dict(n=n,data=packed(ids).hex(),checks=[])
                for mode in modes:
                    chip.call(21,2,expect=0)
                    r=chip.replay(ids,mode)
                    blocks=chip.plan()
                    diff=chip.call(21,1)["result"]
                    row["checks"].append(dict(mode=mode,diff=diff,blocks=blocks,**r))
                    total+=n*6144
                f.write(json.dumps(row,separators=(",",":"))+"\n")
                f.flush()
                ensure(all(c["diff"]==0 for c in row["checks"]),("difference",n))
                if (i+1)%50==0 or i==254:print(i+1,total,flush=True)
    finally:
        wipe(chip)
        chip.ready()

if __name__=="__main__":
    main(RESULTS/sys.argv[1])
