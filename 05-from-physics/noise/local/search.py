"""Exact search for a hierarchical fixed-footprint conversion within each group.

A subtree holds n triples, stores L digits and exports a residual in [0,R).
A node with d private digits joins the two child residuals. The only cost
optimized is the largest root-to-leaf sum of private digits. See README.
"""
from functools import lru_cache
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from support import cells


def synthesize(size):
    powers=[5**k for k in range(cells(8**size,5)+1)]
    states=[8**i for i in range(size+1)]
    full=[cells(x,5) for x in states]
    # k = full[n] - L. A subtree's rounding factor cannot exceed that
    # allowed by the full group. This prunes without an empirical cutoff.
    minimum={}
    ceiling={}
    viable={}
    for n in range(1,size+1):
        viable[n]=[]
        for k in range(full[n]+1):
            space=powers[full[n]-k]
            minimum[n,k]=(states[n]+space-1)//space
            ceiling[n,k]=states[n]*powers[full[size]-full[n]+k]//states[size]
            if minimum[n,k]<=ceiling[n,k]:
                viable[n].append(k)
    split={}

    @lru_cache(None)
    def residual(n,k,u):
        # u = allowed path cost inside this subtree plus k. Zero signals
        # infeasibility. Smaller exported cardinalities always dominate.
        if u>=full[n]:
            return minimum[n,k]
        best=0
        limit=ceiling[n,k]
        ideal=minimum[n,k]
        for a in range(n//2,0,-1):
            b=n-a
            gap=full[a]+full[b]-full[n]
            for x in viable[a]:
                if x+viable[b][0]>u+gap:
                    break
                for y in viable[b]:
                    z=x+y-gap
                    if z>u:
                        break
                    if z<k:
                        continue
                    left=(a,x,u+gap-y)
                    right=(b,y,u+gap-x)
                    r=residual(*left)
                    if not r:
                        continue
                    s=residual(*right)
                    if not s:
                        continue
                    d=z-k
                    m=(r*s+powers[d]-1)//powers[d]
                    if m<=limit and (not best or m<best):
                        best=m
                        split[n,k,u]=(left,right,d)
                        if best==ideal:
                            return best
        return best

    def emit(n,k,u):
        if u>=full[n]:
            return [n,full[n]-k]
        a,b,d=split[n,k,u]
        return [n,d,emit(*a),emit(*b)]

    for u in range(full[size]+1):
        if residual(size,0,u):
            assert residual(size,0,u)==1
            plan=emit(size,0,u)
            residual.cache_clear()
            return dict(size=size,digits=full[size],path=u,tree=plan)
    raise RuntimeError('a single leaf must always be feasible')


if __name__=='__main__':
    if not __debug__:
        sys.exit('Run without -O')
    print(json.dumps({str(n):synthesize(n) for n in (113,111)},sort_keys=True))
