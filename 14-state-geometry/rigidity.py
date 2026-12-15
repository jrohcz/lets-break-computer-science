"""Rigidity at eleven used cuts. Check every finite premise of the
P3 x Q9 obstruction and its small sharp constructions. Standard library.
The step from finite tests to arbitrary hidden histories is in REZY.md.
"""
from collections import Counter
import json
from itertools import product,combinations
from pathlib import Path
from statistics import NormalDist

def T(x,n=1):
    return sum(((x>>((j+n)%8))&1)<<j for j in range(8))

def E(x):
    return {x^(1<<j) for j in range(8)}

def good(x):
    return T(x,4)!=x and (T(x,2)^x).bit_count()>=4

def side(x,t):
    # Nine labels forced at predecessor/successor away from center x.
    return E(T(x,t))|{T(x,2*t)}

def calendar():
    heavy=[]
    cores=[]
    tests=0
    for x in range(256):
        if not good(x):continue
        heavy.append(x)
        assert all(good(T(x,i)) for i in range(8))
        both=side(x,-1)|side(x,1)
        diag={x^(1<<i)^(1<<j) for i in range(8) for j in range(i)}
        assert len(both)==18 and len(diag)==28 and len(both|diag)==46
        assert x not in both|diag
        for y in E(x):
            assert y!=T(y)
            assert T(y) not in diag|{x}|side(x,-1)
            assert T(y) in side(x,1) and T(y)!=T(x,2)
            tests+=1
        # The second compulsory missing neighbor of Q cannot be the first.
        assert T(x,3) not in side(x,-1)
        if all(good(y) for y in E(x)):
            cores.append(x)
            required={T(x,-1),T(x)}|E(x)
            assert len(required)==10
            assert len({T(y,2) for y in E(x)})==8
            for y in E(x):
                assert T(y)!=x and T(y,2) not in required
    assert len(heavy)==192 and len(cores)==32 and 15 in cores
    return dict(good_centers=heavy,cores=cores,edit_tests=tests)

def step(v,i):
    a,z=v
    return (a^(1<<i),z)

def layer(v,z):
    return v[0],z

def near(v):
    x,z=v
    return {step(v,j) for j in range(9)}|{(x,t) for t in (z-1,z+1) if 0<=t<=2}

def space():
    graph={v:near(v) for v in product(range(512),range(3))}
    straight=bends=turns=splits=0
    for y,adj in graph.items():
        assert all(y in graph[v] for v in adj)
        if y[1]==1:
            assert len(adj)==11
            # A vertical edit followed by a horizontal step and a
            # return to the center always touches one neighbor of y.
            for b in [0,2]:
                outer=layer(y,b)
                for t in graph[outer]-{y}:
                    assert t[1]==b and layer(t,1) in adj
                    splits+=1
            continue
        assert len(adj)==10
        second=set.union(*(graph[v] for v in adj))-{y}
        assert len(second)==46
        for j,k in combinations(range(9),2):
            assert (graph[step(y,j)]&graph[step(y,k)])-{y}=={step(step(y,k),j)}
            bends+=1
        for j in range(9):
            x,q=step(y,j),layer(y,1)
            d=layer(x,1)
            assert graph[x]&graph[q]=={y,d}
            diagonal={step(step(y,i),k) for i,k in combinations(range(9),2) if j not in (i,k)}
            assert second-(graph[x]|graph[q])==diagonal and len(diagonal)==28
            restricted=set()
            for k in range(9):
                if k==j:continue
                neighbor=step(y,k)
                options=graph[neighbor]-diagonal-graph[x]-{y}
                assert options=={step(q,k)}
                restricted.update(options)
            z=layer(y,2-y[1])
            assert graph[q]-{d,y}-restricted=={z}
            straight+=1
            for k in range(9):
                w=step(z,k)
                l=layer(w,1)
                assert graph[q]&graph[w]=={z,l}
                assert l in graph[q] and d in graph[q]
                assert (l==d)==(k==j)
                turns+=1
    assert Counter(len(v) for v in graph.values())=={10:1024,11:512}
    return dict(sites=len(graph),horizontal_bends=bends,endpoint_tests=straight,
                opposite_turns=turns,returns=splits)

def examples():
    # Tight W=14 if redundant positions are allowed. The first mark has
    # levels 0/1/2 and is present exactly on level 1. Its exit depends on
    # the current parity of the time position. Seven other marks are straight.
    tours=[x^(x>>1) for x in range(8)]
    def read(v):
        a,b,c=v
        return T((b<<1)|int(a==1),tours.index(c))
    initial=(0,0,0)
    seen={initial};q=[initial]
    for v in q:
        a,b,c=v
        p=tours.index(c)
        before=read(v)
        for k in range(9):
            if k==8:
                h=(a,b,tours[(p+1)%8]) if before not in (0,255) else v
            else:
                i=(p+k)%8
                if i==0:h=(1 if a!=1 else 2*(p%2),b,c)
                else:h=(a,b^(1<<(i-1)),c)
            x,y,z=h
            expect=T(before) if k==8 else before^(1<<k)
            count=abs(x-a)+(b^y).bit_count()+(c^z).bit_count()
            assert read(h)==expect and count==int(expect!=before)
            if h not in seen:q.append(h);seen.add(h)
    assert len(seen)==3*128*8 and len(set(map(read,seen)))==256
    return dict(active_11_lines_sites=len(seen),transitions=9*len(seen),weight=14)

def partitions(n,groups,lo=1):
    if groups==1:
        if n>=lo:yield (n,)
    else:
        for i in range(lo,n//groups+1):
            for tail in partitions(n-i,groups-1,i):
                yield (i,*tail)

def main():
    report=calendar()
    report.update(space())
    report.update(examples())
    z=NormalDist().inv_cdf(1.e-9)
    # Sum=12 minimizes W for nine to eleven active axes. Larger
    # dimensions with one real extra cut have W>=n+3, in particular >=15.
    weights={n:min(sum(v*v for v in p) for p in partitions(12,n)) for n in (9,10,11)}
    assert weights=={9:18,10:16,11:14}
    report['min_weight_multilevel']=weights
    report['window_necessary_at_1']={n:w*z*z/2 for n,w in weights.items()}
    print({k:len(v) if isinstance(v,list) else v for k,v in report.items()})
    Path('results/rigidity.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
