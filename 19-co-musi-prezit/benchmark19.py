"""Interleave recovery methods. Measure CPU intervals and client-side elapsed time separately."""
import json
import random
import sys
import time
from cases import cases
from common import RESULTS,ensure,read_json,connect,close,wipe
from oracle import inference
from restore import on_node

def control(chip,ids):
    wipe(chip)
    chip.replay(ids[:-1],0)
    expected=chip.call(13,ids[-1],1)['result']
    chip.call(27,expect=len(ids))
    chip.call(21,0,expect=0)
    ensure(inference('G',ids,1)==[expected],'reference prediction')
    return expected

def timed(chip,data):
    # Replacing valid K/V, reading comparison bytes and reading files are outside both timers.
    chip.call(21,2,expect=0)
    begin=time.perf_counter_ns()
    recovered,stat=on_node(chip,data)
    split=time.perf_counter_ns()
    token=chip.burst(recovered[-1],1)[0]
    end=time.perf_counter_ns()
    delta=chip.call(21,1)['result']
    chip.call(27,expect=len(recovered))
    return recovered,dict(file_bytes=len(data),restore_ns=split-begin,first_ns=end-begin,
                         first=token[0],diff=delta,**stat)

def run(folder,dest):
    ss=read_json(folder/'sizes.json')
    rng=random.Random(243191)
    ensure(not dest.exists(),'choose an unused output path')
    c=connect()
    try:
        with dest.open('x') as out:
            for name,ids in cases():
                expected=control(c,ids)
                methods=ss[name]['selected']
                blobs={j:(folder/f'{name}-{j}.e19').read_bytes() for j in methods}
                reps=range(-1,7) if name=='story' else range(1)
                for rep in reps:
                    order=list(methods)
                    rng.shuffle(order)
                    for i,j in enumerate(order):
                        found,record=timed(c,blobs[j])
                        row=dict(case=name,rep=rep,index=i,j=j,history_ok=found==ids,**record)
                        out.write(json.dumps(row,separators=(',',':'))+'\n')
                        out.flush()
                        ensure(row['diff']==0 and row['history_ok'] and row['first']==expected,(name,rep,j))
                print(name,'OK',len(methods)*len(reps),flush=True)
    finally:
        close(c)

if __name__=='__main__':
    run(RESULTS/sys.argv[1],RESULTS/sys.argv[2])
