"""Full paired intervention matrix on the M92p, using teacher forcing of each common prefix."""
import json
from pathlib import Path
import random
import socket
import sys
import time
from common import RESULTS, read_json,ensure,connect,close,wipe,PROBES
from node19 import identity

def scan(dest):
    d=read_json(RESULTS/'depth.json')
    order=list(range(253))
    random.Random(190241).shuffle(order)
    done=[json.loads(line) for line in dest.read_text().splitlines()] if dest.exists() else []
    ensure([r['t'] for r in done]==order[:len(done)],'partial table order')
    start=time.monotonic()
    c=connect()
    try:
        identity(c)
        with dest.open('a') as out:
            for index in range(len(done),len(order)):
                t=order[index]
                pair=[]
                retries=0
                for i,x in enumerate(d['xs']):
                    prefix=[0,x]+d['future'][:t]
                    row=[]
                    wipe(c)
                    for q in PROBES:
                        for attempt in range(3):
                            try:
                                c.replay(prefix,4)
                                token=c.call(13,q,1)['result']
                                break
                            except socket.timeout:
                                if attempt==2:raise
                                time.sleep(.05)
                                wipe(c)
                                retries+=1
                        ensure(0<=token<2048,'token range')
                        row.append(token)
                    pair.append(row)
                out.write(json.dumps(dict(t=t,pair=pair,retries=retries),separators=(',',':'))+'\n')
                out.flush()
                for i in range(2):
                    ensure(pair[i]==d['grid'][i][16*t:16*t+16],('branch',i,t))
                if (index+1)%32==0 or index in (0,252):
                    print(index+1,'of 253, elapsed',round(time.monotonic()-start,1),'s',flush=True)
    finally:
        close(c)

if __name__=='__main__':scan(RESULTS/sys.argv[1])
