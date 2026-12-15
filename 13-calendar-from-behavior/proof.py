"""Finite witness and companion checks. Independent of synthesis and toolchain."""
from itertools import combinations, permutations
from collections import Counter
import json
from pathlib import Path
from math import comb

def need(ok):
    if not ok: raise ArithmeticError('certificate failed')

def rotate(x,d):
    return sum(((x>>((i+d)%8))&1)<<i for i in range(8))

def shell(x):
    # Take the *actual* past path through x, not an inverse assumed available.
    for i,j in combinations(range(8),2):
        yield [0,i,j], x^(1<<i)^(1<<j)
    for d in (-1,1):
        for i in range(8):
            yield [d,i], rotate(x,d)^(1<<i)
    for d in (-2,2):
        yield [d], rotate(x,d)

def certificate():
    winners=[]
    for x in range(256):
        block=list(shell(x))
        labels={z for path,z in block}
        if len(labels)==46 and x not in labels:
            winners.append(x)
    x=winners[0]
    need(x==3 and comb(10,2)==45 and comb(11,2)==55)
    # Every endpoint can be distinguished by reading at most 8 outputs.
    labels=[x]+[z for path,z in shell(x)]
    traces={tuple(rotate(z,k)&1 for k in range(8)) for z in labels}
    need(len(traces)==47)
    # Verify the specified predecessor history from reset.
    start=rotate(x,-2)
    need(start==12 and rotate(rotate(start,1),1)==x)
    # For stationary data find every optimal 3-bit phase assignment at p(0)=0.
    costs=Counter()
    solutions=[]
    for tail in permutations(range(1,8)):
        p=(0,)+tail
        cost=sum((a^b).bit_count() for a,b in zip(p,p[1:]+p[:1]))
        costs[cost]+=1
        if cost==8: solutions.append(p)
    g=tuple(i^(i>>1) for i in range(8))
    need(g in solutions and min(costs)==8)
    # Construct and verify the tight upper bound without relying on Verilog.
    def decode(q,j): return rotate(q,j)
    def step(q,j,a):
        if a==8: return q,(j+(q not in (0,255)))%8
        return q^(1<<((j+a)%8)),j
    def physical(q,j): return q|(g[j]<<8)
    seen={(0,0)}
    queue=[(0,0)]
    changes=Counter()
    for q,j in queue:
        y=decode(q,j)
        for a in range(9):
            u,v=step(q,j,a)
            if (u,v) not in seen:
                seen.add((u,v))
                queue.append((u,v))
            need(decode(u,v)==(rotate(y,1) if a==8 else y^(1<<a)))
            d=(physical(q,j)^physical(u,v)).bit_count()
            need(d==int(a!=8 or y not in (0,255)))
            changes[d]+=1
    need(len(seen)==2048)
    return dict(center=x,from_reset=['edit 2','edit 3','tick','tick'],
                shell=list(shell(x)),centers=len(winners),phase_histogram=dict(sorted(costs.items())),
                optimal_phases=len(solutions),phase=g,reachable=len(seen),transitions=dict(changes))

if __name__=='__main__':
    r=certificate()
    print({k:v for k,v in r.items() if k!='shell'})
    Path('certificate.json').write_text(json.dumps(r,indent=2)+'\n')
