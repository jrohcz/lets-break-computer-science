"""Pass the complete record to the decoder on the M92p. No local inference."""
import argparse
from pathlib import Path
from common import VOC,connect,close,wipe,ensure,save
from node19 import identity,restore

def direct(data,count):
    ensure(16<=len(data)<=400 and 1<=count<=min(240,255-data[8]),'size or context')
    c=connect()
    try:
        identity(c)
        wipe(c)
        first=restore(c,data,True)
        ensure(first['result']<2048,'token range')
        out=[first['result']]
        if count>1 and out[0]!=1:
            out.extend(r[0] for r in c.burst(out[0],count-1))
        return dict(first=first,tx=24+len(data),rx=48,continued=out,
                    pos=c.call(27,expect=data[8]+len(out))['result'],signature=c.signature())
    finally:
        close(c)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--count',type=int,required=True)
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.out:ensure(not a.out.exists(),'choose an unused output path')
    r=direct(a.file.read_bytes(),a.count)
    if a.out:save(a.out,r)
    print(''.join(VOC[t] for t in r['continued']))
