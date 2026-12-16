"""Complete one fixed family, preserving every observed output and retry count."""
import argparse
import json
import socket
import time
from common import RESULTS, PROBES, connect, close, ensure, wipe

def observed(chip,x):
    chip.replay([0],1)
    stream=chip.burst(x,8)
    natural=[r[0] for r in stream]
    answers=[]
    for q in PROBES:
        chip.replay([0,x],4)
        r=chip.call(13,q,1)
        ensure(0<=r['result']<2048,'token range')
        answers.append(r['result'])
    return dict(x=x,natural=natural,answers=answers)

def run(dest):
    if dest.exists():
        rows=[json.loads(line) for line in dest.read_text().splitlines()]
        ensure([r["x"] for r in rows]==list(range(4,4+len(rows))),'incomplete prefix')
    else:
        rows=[]
    start=4+len(rows)
    if start==2048: return
    c=connect()
    t0=time.monotonic()
    try:
        wipe(c)
        with dest.open('a') as out:
            for x in range(start,2048):
                for retry in range(3):
                    try:
                        r=observed(c,x)
                        break
                    except socket.timeout:
                        if retry==2: raise
                        time.sleep(.05)
                        wipe(c)
                row=dict(**r,repeat=retry)
                out.write(json.dumps(row,separators=(',',':'))+'\n')
                out.flush()
                if x%256==255 or x==start:
                    print('Through',x,'in',round(time.monotonic()-t0,2),'s',flush=True)
    finally:
        close(c)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('file',help='new output in results/ or incomplete file to continue')
    run(RESULTS/p.parse_args().file)
