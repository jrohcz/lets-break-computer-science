"""Observe 172 possibilities from each selected start on M92p while the
original model is still present. Repeated histories need only one replay."""
from past import *
import socket
SEEDS=[8,9,512,513,2571,175938,1,4]
QUERY=(268,1777)
DATA=OUT/'original.jsonl'
def selected():
    ensure([VOC[t] for t in QUERY]==[' and',' farmer'],'question')
    return sorted({x^d for x in SEEDS for d in OFF})

def observe():
    sys.path.insert(0,str(E21))
    from silicon import connected,restore,ask_all
    y=raw()
    work=selected()
    c=connected()
    done=rows(DATA) if DATA.exists() else []
    try:
        if not done:ensure(c.read(60,7)==0,'first state')
        with DATA.open('a') as log:
            for i,x in enumerate(work):
                if i<len(done):
                    ensure(done[i]['x']==x and done[i]['got']==(284,364)[y[x]],'resume')
                    continue
                for attempt in range(3):
                    try:
                        r=restore(c,x,False)
                        v=ask_all(c,[QUERY])[0]
                        break
                    except socket.timeout:
                        if attempt==2:raise
                write_row(log,x=x,got=v,trial=r,retries=attempt)
                ensure(v==(284,364)[y[x]],'original model')
                if (i+1)%256==0:print(i+1,'of',len(work),flush=True)
    finally:
        c.reset()
        ensure(c.read(60,6)==c.read(60,7)==0,'restored')
        c.sock.close()

def validate_original():
    data=rows(DATA);work=selected();y=raw()
    ensure([r['x'] for r in data]==work,'cases')
    lookup={}
    for x,r in zip(work,data):
        ensure(r['got']==(284,364)[y[x]] and r['trial']['result']==19,'observed answer')
        lookup[x]=r['got']
    for d in (0,)+ONE:ensure(lookup[8^d]==lookup[9^d],'one correction insufficient')
    ensure([lookup[v] for v in (8,9,1032,1033,1024,1025)]==[284]*5+[364],'two edits')
    ensure([lookup[v] for v in (513,2571,512,2570)]==[364,364,284,364],'box')
    ensure([lookup[v] for v in (512,513,516,131585,131588)]==[284,364,364,284,364],'lamp')
    ensure(lookup[4]!=lookup[131076],'extra high bit')
    return len(work)

if __name__=='__main__':
    if '--live' in sys.argv:observe()
    print('original x86 replays',validate_original())
