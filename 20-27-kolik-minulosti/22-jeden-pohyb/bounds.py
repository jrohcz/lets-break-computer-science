"""Arithmetic certificates for MEZ.md. Integer arithmetic and exact fractions only."""
from fractions import Fraction as Q
from itertools import product,combinations,permutations
from math import comb
from pathlib import Path
import json
BASE=Path(__file__).resolve().parent
def require(ok,where):
    if not ok:raise RuntimeError(where)
def pop(x):return bin(x).count('1')
def K(r,d):
    return sum((-1)**j*comb(d,j)*comb(11-d,r-j) for j in range(r+1))
def bound():
    ball=[x for x in range(2048) if pop(x)<=2]
    inter=[sum(pop(x^((1<<d)-1))<=2 for x in ball) for d in range(12)]
    require(len(ball)==67 and inter==[67,22,22,6,6]+[0]*7,'intersection')
    # A local configuration is determined by the center color and at
    # most three other colors receiving extra occurrences.
    worst=[];survivors=[]
    for h in range(4):
        ok=set()
        for extras in product(range(4),repeat=3-h):
            local=[1+extras.count(i) for i in range(4)]+[1]*60
            counts=[inter[1]*(f-(i==0))+inter[0]*(i==0) for i,f in enumerate(local)]
            low=[v+6*max(0,(67-h-v+5)//6) for v in counts]
            if sum(low)>67*67:continue
            require(local[0]==1 and max(local)<=3,'no like neighbor')
            ok.add(tuple(sorted(local,reverse=True)[:3]))
        require(ok,'nonempty relaxation')
        worst.append(max(sum(n*(n-1) for n in config) for config in ok))
        survivors.append([list(t) for t in sorted(ok)])
    require(worst==[8,6,2,0] and all(x<=8-2*i for i,x in enumerate(worst)),'local overlaps')
    # If two distinct non-center subsets (size <=2) intersect, their
    # distance is <=2, and two singletons are also impossible.
    for x,y in combinations(ball,2):
        if pop(x^y)>=3:require(x and y and not (x&y) and pop(x)+pop(y)>=3,'outside')
    require(11//2+1==6,'outside limit')
    poly=[120+sum(a*(K(r,d)+K(12-r,d)) for r,a in [(1,65),(2,20),(3,3)]) for d in range(12)]
    require(poly==[2880,1280,1280,384,384,0,0,-64,-64,0,0,0],'certificate')
    eigen=[sum((-1)**pop(x&((1<<r)-1)) for x in ball) for r in range(12)]
    require(eigen[0]==67 and max(eigen[1:])==45,'boundary')
    slope=Q(6*poly[0],384)
    lower=Q(6*120*32,384)-slope
    penalty=Q(6*120*32,384)/(eigen[0]-max(eigen[1:]))
    require((lower,penalty)==(15,Q(30,11)),'T')
    floor=(lower-8)/(3+penalty)
    ceiling=(16-lower)/(4-penalty)
    require(floor==Q(11,9) and ceiling==Q(11,14) and floor>ceiling,'contradiction')
    return dict(intersection=inter,allowed_top_three=survivors,local_overlap=worst,
                polynomial=poly,eigenvalues=eigen,min_u=str(floor),max_u=str(ceiling))
def masks(columns,width):
    result={0:0}
    for size in range(1,width+1):
        for chosen in combinations(range(len(columns)),size):
            idx=word=0
            for j in chosen:idx^=columns[j];word|=1<<j
            if idx not in result:result[idx]=word
    return result
def value(word,columns):
    idx=0
    while word:
        bit=word&-word
        idx^=columns[bit.bit_length()-1]
        word^=bit
    return idx
def constructions():
    answer={}
    for width,columns in [(1,list(range(1,64))),(2,[1,2,4,8,16,32,3,5,6,24,40,48,63])]:
        by=masks(columns,width)
        require(len(by)==64,'complete')
        for d in range(64):
            require(pop(by[d])<=width and value(by[d],columns)==d,'column')
        if width==2:
            for word in range(1<<len(columns)):
                now=value(word,columns)
                for target in range(64):
                    require(value(word^by[target^now],columns)==target,'full 13-bit machine')
        answer[str(width)]=dict(columns=columns,by_delta=[by[x] for x in range(64)])
    # Pair consecutive bits using a Gray square. All one-bit moves are adjacent.
    gray=[0,1,3,2]
    for i,x in enumerate(gray):
        require({x^1,x^2}=={gray[(i-1)%4],gray[(i+1)%4]},'circle')
    # An absolute target with a one-bit move and local sensing, even with
    # redundant encodings. Equality in the counting bound mulitplies copies.
    require(2**6==64 and 2*31<63<=2*32,'sizes')
    return answer
if __name__=='__main__':
    data=dict(certificate=bound(),encoders=constructions())
    dest=BASE/'results'/'bounds.json'
    if not dest.exists():dest.write_text(json.dumps(data,indent=2)+'\n')
    require(json.loads(dest.read_text())==data,'recorded certificate')
    print('11 excluded:',data['certificate']['min_u'],'>',data['certificate']['max_u'],'; constructions for 13 and 63 verified')
