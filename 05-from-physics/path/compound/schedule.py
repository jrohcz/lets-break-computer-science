"""Minimum path in one symmetric 131-ary family with a mixed-radix root."""
from math import isqrt
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from plan import square,fingerprint,N,HEIGHT

BASE=131
CELLS=41931
HEADER=7
S=(CELLS-HEADER)//3  # full three-position data blocks
HEAD=BASE**2*5
EXTRA=5**2           # two private positions alongside the root's triples
BUDGET=BASE**S*EXTRA*HEAD
EXPLORE=4


def classes(n):
    v=7**n
    for i in range(n+1):
        yield v
        v=v*(n-i)//(7*(i+1))


def limits():
    # If a subtree already exceeds this capacity before further roundings,
    # even perfect use of all slack above it cannot make the root fit.
    bounds=[BUDGET]
    while len(bounds)<HEIGHT+1:
        bounds.insert(0,isqrt(bounds[0]))
    ceiling=[0]
    for h in range(1,HEIGHT):
        size=1<<h
        coeff=list(classes(size))
        assert sum(coeff)==8**size
        for s in range(S//(N//size),-1,-1):
            t=BASE**s
            low=sum((x-1)//t+1 for x in coeff)
            if low*t<=bounds[h]:
                ceiling.append(s)
                break
        assert len(ceiling)==h+1
    return bounds,ceiling+[S]


def solve():
    bounds,cap=limits()
    minimum=S-sum(cap[1:-1])
    print('cumulative width ceilings',cap,'initial path bound',minimum)
    seen=Counter()
    def descend(h,previous,p,remain,path):
        seen[h]+=1
        c=square(p)
        assert sum(c)==sum(p)**2
        for drop in (range(remain+1) if h<HEIGHT else [0]):
            s=cap[h]-drop
            d=s-2*previous
            if d<0:
                break
            factor=BASE**d*(EXTRA if h==HEIGHT else 1)
            q=[(x-1)//factor+1 for x in c]
            if h<HEIGHT and sum(q)*BASE**s>bounds[h]:
                continue
            row=(s,d,sum(q),max(q),max(c),fingerprint(q))
            if h==HEIGHT:
                if sum(q)<=HEAD:
                    return path+[row]
                return
            found=descend(h+1,s,q,remain-drop,path+[row])
            if found:
                return found
    for penalty in range(EXPLORE+1):
        seen.clear()
        plan=descend(1,0,[7,1],penalty,[])
        print('budget',minimum+penalty,'prefixes tried',sum(seen.values()),'root tests',seen[HEIGHT],
              'feasible',bool(plan))
        if plan:
            assert sum(r[1] for r in plan)==minimum+penalty
            return plan
    raise AssertionError('no solution within search budget')


def certify(plan):
    assert CELLS==3*S+2+HEADER
    assert BASE**(CELLS//3-1)*25 < 1<<98304 <= BUDGET
    assert len(plan)==HEIGHT and plan[-1][0]==S
    print('height cumulative_blocks local_blocks labels max_class max_convolution fingerprint')
    p=[7,1]
    prev=0
    for h,row in enumerate(plan,1):
        s,d,total,peak,ways,check=row
        assert s==d+2*prev and d>=0
        c=square(p)
        f=BASE**d*(EXTRA if h==HEIGHT else 1)
        q=[(x-1)//f+1 for x in c]
        assert total==sum(q) and max(q)==peak and ways==max(c) and fingerprint(q)==check
        assert sum(p)<2**32 and max(q)<2**32 and sum(c)<2**64 and f<2**64
        print(h,*row)
        p,prev=q,s
    assert sum(p)<=HEAD
    print('header',sum(p),'of',HEAD,'storage',CELLS,'query',HEADER,
          'edit',3*sum(r[1] for r in plan)+9)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    certify(solve())
