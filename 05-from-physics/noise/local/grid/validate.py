"""Check the supplied code without a solver, an RTL model, or a memory model."""
from itertools import product,combinations
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
NEAR=(7,3,5,6)
FAR=(0,1,2,4)


def pair(code,t,w,x):
    if x in NEAR:
        return (code['grid'][w][t],NEAR.index(x))
    return tuple(code['extra'][w][t][FAR.index(x)])


def encode(code,v):
    a,b,w=v
    return pair(code,0,w,a)+pair(code,1,w,b)


def verify(code):
    assert len(set(map(tuple,code['grid'])))==8
    for t in range(2):
        cases=[{pair(code,t,w,x) for x in range(8)} for w in range(8)]
        assert all(len(s)==8 for s in cases)
        for v,w in combinations(range(8),2):
            if code['grid'][v][t]!=code['grid'][w][t]:
                assert not cases[v]&cases[w]
    book={v:encode(code,v) for v in product(range(8),repeat=3)}
    assert len(set(book.values()))==512
    assert all(len(x)==4 and all(isinstance(d,int) and 0<=d<5 for d in x) for x in book.values())
    changes=Counter()
    for before,src in book.items():
        for i,j in product(range(3),range(3)):
            after=list(before)
            after[i]^=1<<j
            dst=book[tuple(after)]
            data=sum(a!=b for a,b in zip(src,dst))
            answer=int(before.count(7)!=after.count(7))
            assert 1<=data<=2-answer,(before,after,src,dst)
            changes[data,answer]+=1
    assert sum(changes.values())==4608
    assert changes[1,1]==1152
    print('512 distinct words over five symbols verified')
    print('all 4608 directed changes (data changes, answer changes):',sorted(changes.items()))
    print('maximum changes including separate Gray count: 2')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    verify(json.loads(Path(sys.argv[1] if len(sys.argv)>1 else HERE/'code.json').read_text()))
