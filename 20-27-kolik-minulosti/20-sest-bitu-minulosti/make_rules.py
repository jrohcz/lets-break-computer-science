"""Derive a small program solely from the observed response matrix."""
from collections import Counter
import sys
from common import *
from reader import Reader
def derive(m):
    base=0;extra=[]
    for q in ALL:
        y=[m[s][q-4] for s in range(64)]
        mode=Counter(y).most_common(1)[0][0]
        base|=mode<<(11*(q-4))
        for value in sorted(set(y)-{mode}):
            mask=sum(1<<i for i,t in enumerate(y) if t==value)
            extra.append((q-4)|(value<<11)|(mask<<22))
    tail=2047
    for v in reversed(extra):tail=(tail<<86)|v
    nbits=SIZE*11+86*len(extra)+11
    return b'E20\x01'+(base|(tail<<(SIZE*11))).to_bytes((nbits+7)//8,'little')
def validate(write=False):
    m={r['s']:r['y'] for r in rows(OUT/'sky.jsonl')}
    data=derive(m)
    path=ROOT/'rules.e20'
    if write and not path.exists():path.write_bytes(data)
    ensure(data==path.read_bytes(),'rules')
    reader=Reader(data)
    ensure(all([reader.ask(s,q) for q in ALL]==m[s] for s in range(64)),'rules mismatch')
    print('rules',len(data),'B',len(reader.extra),'nonconstant questions',len(m)*SIZE,'exact')
if __name__=='__main__':validate('--record' in sys.argv)
