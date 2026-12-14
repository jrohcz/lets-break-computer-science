"""Pack a feedback tree by sharing addresses across disjoint message sets."""
from bisect import bisect_left
from collections import defaultdict
from functools import lru_cache
import gzip
import hashlib
import json
from pathlib import Path
from random import Random
import sys
from check import SETS, load


def indices(a,b,c):
    return (a+b+c, a+c, b+c, c)


class Library:
    """Find a smallest checked child layout dominating each demand."""
    def __init__(self, candidates, layouts):
        self.items = sorted((layouts[i]['width'],i) for i in range(len(layouts)))
        self.lookup = []
        for j in range(4):
            groups = defaultdict(int)
            for k,(_,i) in enumerate(self.items):
                groups[indices(*candidates[i][0])[j]] |= 1<<k
            bounds = sorted(groups)
            allowed = [0]*(len(bounds)+1)
            for i in reversed(range(len(bounds))):
                allowed[i] = allowed[i+1] | groups[bounds[i]]
            self.lookup.append((bounds,allowed))

    @lru_cache(maxsize=200000)
    def get(self,a,b,c):
        if a+b+c <= 1:
            return 0,-1
        mask = -1
        for need,(bounds,allowed) in zip(indices(a,b,c),self.lookup):
            mask &= allowed[bisect_left(bounds,need)]
            if not mask: return None
        return self.items[(mask & -mask).bit_length()-1]


def signatures(runs):
    # Two support bits for each run of equal targets in the template.
    masks=[0]*65
    for j,(slot,n) in enumerate(runs):
        group,x=divmod(slot,60)
        if group!=1:
            for y in SETS[0][x]: masks[y] |= 1<<(2*j)
        if group!=0:
            for y in SETS[1][x]: masks[y] |= 2<<(2*j)
    return masks


def summarize(signature,runs):
    # Ignore chip identity for physical ownership. The encoder has none.
    need=[0,0,0]
    active=0
    for i,(_,n) in enumerate(runs):
        s=(signature>>(2*i)) & 3
        if s:
            active |= 1<<i
            need[s-1]+=n
    return tuple(need),active


def allocate(buckets,widths,active):
    # Siblings sharing even one possible message get disjoint addresses.
    # Split the positions of a child freely across the parent's free list.
    neighbors={i:[j for j in buckets if j!=i and active[i]&active[j]] for i in buckets}
    degree={i:sum(widths[j] for j in neighbors[i]) for i in buckets}
    def greedy(order):
        used=defaultdict(int)
        alloc={}
        n=0
        for i in order:
            m=0
            for j in neighbors[i]: m|=used[j]
            free=~m
            a=[]
            for _ in range(widths[i]):
                p=free&-free
                free-=p
                used[i]|=p
                a.append(p.bit_length())  # offsets start at one
            if a: n=max(n,a[-1])
            alloc[i]=a
        return n+1,alloc
    orders=[buckets,buckets[::-1]]
    for key in (widths.get,degree.get,lambda i:len(neighbors[i]),
                lambda i:widths[i]*degree[i],lambda i:active[i].bit_count(),
                lambda i:active[i]&-active[i]):
        orders.append(sorted(buckets,key=key,reverse=True))
    rng=Random(311)
    for _ in range(10):
        orders.append(rng.sample(buckets,len(buckets)))
    return min(map(greedy,orders),key=lambda p:p[0])


def pack(template,library):
    _,runs=template
    sig=signatures(runs)

    @lru_cache(None)
    def describe(m):
        need,active=summarize(m,runs)
        choice=library.get(*need)
        return (choice[0],choice[1],active) if choice else None

    # Drop a readout if the same messages with the same or more possible
    # devices already have to be handled by a different branch.
    heads=[]
    for m in sorted(set(sig)-{0},key=lambda m:(-m.bit_count(),m)):
        if not any(m&z==m for z in heads):
            heads.append(m)
    # Merge overlapping branches if their union still fits and uses at
    # most as many positions as the separate disjoint allocations.
    while True:
        candidates=[]
        for i,m in enumerate(heads):
            w,_,a=describe(m)
            for n in heads[:i]:
                v,_,b=describe(n)
                if not a&b: continue
                z=describe(m|n)
                if z is not None and z[0] <= w+v:
                    candidates.append((w+v-z[0],(a&b).bit_count(),m,n))
        if not candidates:break
        _,_,m,n=max(candidates)
        heads=[z for z in heads if z&(m|n)!=z]+[m|n]
    heads.sort()
    width,space=allocate(heads,{m:describe(m)[0] for m in heads},
                        {m:describe(m)[2] for m in heads})
    terms=[[m,describe(m)[1],space[m]] for m in heads]
    return dict(width=width,arcs=terms)


def compile_all(policy):
    archives={0:[]}
    for d in range(1,7):
        library=Library(policy.get(d-1,[]),archives[d-1])
        layouts=[pack(template,library) for template in policy[d]]
        archives[d]=layouts
        widths=[t['width'] for t in layouts]
        print('depth',d,'templates',len(layouts),'width range',min(widths),max(widths),
              'branches',sum(len(t['arcs']) for t in layouts),flush=True)
        library.get.cache_clear()
    return archives


def run():
    data=compile_all(load())
    raw=json.dumps(data,separators=(',',':')).encode()
    file=Path(sys.argv[1])
    if file.exists():
        assert raw==gzip.decompress(file.read_bytes())
    else:
        file.write_bytes(gzip.compress(raw,mtime=0))
    print('expanded JSON bytes',len(raw),'sha256',hashlib.sha256(raw).hexdigest())
    print('read depth 6, programmed positions',data[6][0]['width'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2: sys.exit('usage: python3 pack.py output.json.gz')
    run()
