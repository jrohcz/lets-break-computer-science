"""Run on the unmodified E17. Every question starts from the complete teacher-forced prefix."""
import random
import socket
import sys
import time
from common import inputs,OUT,PROBES,P,ensure,write_row
from wire import Chip

def run(dest):
    inputs()
    ensure(not dest.exists(),'use a new path')
    c=Chip()
    c.e17()
    rng=random.Random(170019)
    order=[(s,q) for s in range(64) for q in PROBES]
    rng.shuffle(order)
    start=time.monotonic()
    try:
        with dest.open('x') as f:
            for i,(s,q) in enumerate(order):
                for attempt in range(3):
                    try:
                        c.reset()
                        c.page(s)
                        for x in P: c.step(x,False)
                        back=c.page(0)
                        answer=c.step(q,True)
                        break
                    except socket.timeout:
                        if attempt==2:raise
                write_row(f,s=s,q=q,y=answer,back=back,retries=attempt)
                if (i+1)%128==0:print(i+1,round(time.monotonic()-start,1),'s',flush=True)
    finally:
        c.page(0)
        c.reset()
        c.sock.close()

if __name__=='__main__':run(OUT/sys.argv[1])
