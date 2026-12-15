"""Calendar action geometry. No electronics or cost model in the state search."""
from itertools import product, combinations
from collections import Counter
import math
import csv
import json
from pathlib import Path

B='P2'
# A walk consists of simultaneous positions. Adjacent rows move just one point.
# Line ends are never neighbors. An angle can wrap.
def reflected(i): return i^(i>>1)
def gray_tuple(i,n): return tuple((reflected(i)>>j)&1 for j in range(n))
def rectangle(n):
    return [(x,0) for x in range(n)]+[(x,1) for x in reversed(range(n))]
# (occupancy medium, phase media, path through phase space)
DESIGNS={
    'B11': (B, [B]*3, [gray_tuple(i,3) for i in range(8)]),
    'P3': (B, ['P3']*2, [(0,0),(1,0),(2,0),(2,1),(2,2),(1,2),(0,2),(0,1)]),
    'P4': (B, ['P4',B], rectangle(4)),
    'P8': (B, ['P8',B], rectangle(8)),
    'C4': ('C4',['C4',B], rectangle(4)),
    'C8': ('C8',['C8'], [(i,) for i in range(8)]),
    'Mix': ('C4',['C8'], [(i,) for i in range(8)]),
    'Rotor': (B,['C8'], [(i,) for i in range(8)])
}
MAIN=tuple(DESIGNS)
DESIGNS['Relief']=(B,['P16','P16'],list(product(range(16),repeat=2)))
def q(a): return int(a[1:])
def length(d):return 7 if d=="Relief" else 8 if DESIGNS[d][0]==B else 4
def axes(d):
    data,p,_=DESIGNS[d]
    return [data]*length(d)+p
def space(ax): return product(*(range(q(a)) for a in ax))
def rotate(x,d):
    return sum(((x>>((j+d)%8))&1)<<j for j in range(8))
def location(s):
    return 16*s[7]+s[8],sum(s[j]<<j for j in range(7))
def phase(d,s):
    if d=='Relief':
        from relief import label
        return label(location(s)[0])[0]
    return DESIGNS[d][2].index(tuple(s[length(d):]))
def contents(d,s):
    if d=='Relief':
        from relief import label
        k,z=location(s)
        return z+128*label(k)[1]
    if length(d)==8: return sum(s[j]<<j for j in range(8))
    return sum(reflected(s[j]%4)<<(2*j) for j in range(4))
def read(d,s): return rotate(contents(d,s),phase(d,s))
def move(d,s,action):
    if d=='Relief':
        from relief import move as on_surface
        k,z=on_surface(location(s),action)
        return tuple((z>>j)&1 for j in range(7))+divmod(k,16)
    p=phase(d,s)
    n=length(d)
    if action==8:
        if contents(d,s) in (0,255): return s
        path=DESIGNS[d][2]
        return s[:n]+path[(p+1)%len(path)]
    j=(action+p)%8
    if n==8:
        return s[:j]+(1-s[j],)+s[j+1:]
    i=j//2
    # In either ring the sites read 00 01 11 10 in cyclic order.
    # A forward step changes the first mark at even sites, the second at odd sites.
    z=(s[i]+(1 if (s[i]-j)%2==0 else -1))%q(DESIGNS[d][0])
    return s[:i]+(z,)+s[i+1:]
def step_axis(ax,s,t):
    dif=[i for i in range(len(s)) if s[i]!=t[i]]
    if not dif: return -1,0
    assert len(dif)==1
    i=dif[0]
    a=ax[i]
    delta=t[i]-s[i]
    if a[0]=='C': delta=(delta+1)%q(a)-1
    assert delta in (-1,1)
    return i,delta

def run(d):
    if d=="Relief":
        from relief import pattern
        for s in space(axes(d)):
            assert read(d,s)==pattern(location(s))
        data=json.loads(Path('results/relief_proof.json').read_text())
        return dict(design=d,geometry=','.join(axes(d)),elements=9,reachable=data['reachable'],
                    checks=data['checked'],tick=254/256,edit=1.,arcs='enumerated separately in relief.csv')
    ax=axes(d)
    home=(0,)*len(ax)
    todo=[home]
    seen={home}
    futures=Counter()
    stats=Counter()
    arcs=[set() for _ in ax]
    for s in todo:
        x=read(d,s)
        futures[x]+=1
        for a in range(9):
            t=move(d,s,a)
            # Oracle independent of the physical path.
            expect=x//2+(x%2)*128 if a==8 else x^(1<<a)
            assert all(0<=l<q(k) for l,k in zip(t,ax))
            assert read(d,t)==expect
            i,delta=step_axis(ax,s,t)
            assert (i>=0)==(x!=expect)
            stats[(a==8,i>=0)]+=1
            if i>=0: arcs[i].add((s[i],t[i]))
            if t not in seen:
                todo.append(t)
                seen.add(t)
    assert len(futures)==256
    assert len(set(futures.values()))==1
    assert len(seen)==math.prod(q(a) for a in ax[:length(d)])*len(DESIGNS[d][2])
    for a in range(9):
        assert len({move(d,s,a) for s in seen})==len(seen)
    return {'design':d,'geometry':','.join(ax),'elements':len(ax),'reachable':len(seen),
            'checks':9*len(seen),'tick':stats[(True,True)]/len(seen),'edit':stats[(False,True)]/(8*len(seen)),
            'arcs':','.join(str(len(s)) for s in arcs)}
def binary_shell():
    x=3
    states=[x^(1<<i)^(1<<j) for i,j in combinations(range(8),2)]
    states += [rotate(x,d)^(1<<i) for d in (-1,1) for i in range(8)]
    states += [rotate(x,d) for d in (-2,2)]
    assert len(set(states+[x]))==47 and math.comb(10,2)==45
    return states
def perimeter(a,b):
    # All simple eight-edge round trips rooted at (0,0).
    # All endpoints and interiors obey unit distance, including the closing edge.
    def walk(path):
        i,j=path[-1]
        if len(path)==8:
            if i+j==1:yield path
        else:
            for v in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if 0<=v[0]<a and 0<=v[1]<b and v not in path:
                    yield from walk(path+[v])
    return list(walk([(0,0)]))
def independent():
    # The proof for two independent motion axes uses no restriction on
    # duplicate phase labels: after any tick-only transient, a walk must
    # contain a cycle of length divisible by 8 on a period-8 agenda.
    shapes=[]
    for a in range(2,9):
        for b in range(2,a+1):
            if a+b<=6:
                paths=perimeter(a,b)
                shapes.append([a,b,len(paths)])
    assert [r[:2] for r in shapes if r[2]]==[[3,3],[4,2]]
    return shapes

def export(rows,out):
    with open(out,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def main():
    rows=[run(d) for d in DESIGNS]
    export(rows,'results/geometry.csv')
    print(Path('results/geometry.csv').read_text())
    # Test the unit embeddings used in the spacing bound at every site pair.
    embedding={}
    for k in ['P2','P3','P4','P8','P16','C4','C8']:
        n=q(k)
        if k[0]=='P': code=[(1<<j)-1 for j in range(n)]
        else:
            code=[(1<<j)-1 if j<n//2 else (1<<(n//2))-(1<<(j-n//2)) for j in range(n)]
        for i,j in combinations(range(n),2):
            assert (code[i]^code[j]).bit_count()==(j-i if k[0]=='P' else min(j-i,n+i-j))
        embedding[k]=code
    centers=[rotate(3,d) for d in (-1,1)]+[3^(1<<j) for j in range(8)]
    assert len(set(centers))==10
    cert={'binary_shell':binary_shell(),'distinct_neighbors':centers,'embeddings':embedding,
          'phase_rectangles':independent(),'tours':{d:x[2] for d,x in DESIGNS.items() if d!='Relief'}}
    Path('results/geometry.json').write_text(json.dumps(cert,indent=2)+'\n')
if __name__=='__main__':main()
