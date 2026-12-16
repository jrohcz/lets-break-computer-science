"""Find a small set of probes and export a readily checked counting argument."""
from collections import Counter
import itertools as it
from common import *
def split(m,ids):
    groups={}
    for s in range(64):
        key=tuple(m[s][q-4] for q in ids)
        groups.setdefault(key,[]).append(s)
    return list(groups.values())
def lower(m):
    arity={q:len(split(m,[q])) for q in ALL}
    tri=[q for q in ALL if arity[q]==3]
    bmax=min(max(map(len,split(m,[q]))) for q in ALL if arity[q]<=2)
    ensure(max(arity.values())==3 and len(tri)==4 and bmax>32,'binary case')
    cert=[]
    for k in range(1,len(tri)+1):
        for T in it.combinations(tri,k):
            largest=max(split(m,T),key=len)
            ensure(len(largest)>2**(6-k),'remaining binary tests')
            cert.append(dict(T=list(T),indistinguishable=largest,capacity=2**(6-k)))
    return dict(binary_largest_at_least=bmax,ternary_cases=cert)
def fixed(m):
    # Enumerate all choices of ternary columns first. Remaining columns
    # can split each surviving class into at most 2^k subclasses.
    options={}
    cnt=lambda x:bin(x).count('1')
    for q in ALL:
        p=split(m,[q])
        if len(p)==2:
            bits=sum(1<<s for s in p[0])
            options.setdefault(bits,q)
    masks=sorted(options,key=lambda b:abs(cnt(b)-32))
    visited=0
    def dfs(groups,k,i):
        nonlocal visited
        visited+=1
        if not groups:return []
        if not k:return None
        cap=1<<(k-1)
        for j in range(i,len(masks)-k+1):
            b=masks[j]
            left=[]
            for g in groups:
                a=g&b
                z=g^a
                if cnt(a)>cap or cnt(z)>cap:break
                if a and a&(a-1):left.append(a)
                if z and z&(z-1):left.append(z)
            else:
                r=dfs(left,k-1,j+1)
                if r is not None:return [options[b]]+r
        return None
    record=[]
    tri=[q for q in ALL if len(split(m,[q]))==3]
    for T in (list(t) for i in range(len(tri)+1) for t in it.combinations(tri,i)):
        visited=0
        groups=[sum(1<<s for s in g) for g in split(m,T) if len(g)>1]
        r=dfs(groups,7-len(T),0)
        ensure(r is None,('seven possible',T,r))
        record.append(dict(ternary=T,nodes=visited))
    # Construct the upper bound without hard-coding the selected ids.
    left=[(a,b) for a in range(64) for b in range(a)]
    ids=[]
    while left:
        q=max(ALL,key=lambda t:sum(m[a][t-4]!=m[b][t-4] for a,b in left))
        ids.append(q)
        left=[(a,b) for a,b in left if m[a][q-4]==m[b][q-4]]
    ensure(len(ids)==8 and len(split(m,ids))==64,'eight')
    return dict(binary_partitions=len(masks),excluded_seven=record,ids=ids)

def adaptive(m):
    from functools import lru_cache
    def mask(g):return sum(1<<s for s in g)
    def n(g):return bin(g).count('1')
    def labels(q):return [(mask(g),m[g[0]][q-4]) for g in split(m,[q])]
    patterns={q:labels(q) for q in ALL if len(split(m,[q]))>1}
    outliers=0
    for q,bins in patterns.items():
        if len(bins)==3 and q!=61:outliers|=min(bins,key=lambda z:n(z[0]))[0]
    # Remove the rarest third answers. All except q=61 are now binary.
    # Within each q=61 outcome, at most 2^d ordinary rows can be identified.
    simple=[b&~outliers for b,_ in patterns[61]]
    def viable(g,d):
        return (all(n(b&g)<=1<<d for b in simple)
                and n(g&~outliers)<=3*(1<<(d-1)) if d else n(g)==1)
    @lru_cache(None)
    def tree(g,d):
        if n(g)==1:return g.bit_length()-1
        if not viable(g,d):return None
        choices=[]
        for q,bins in patterns.items():
            groups=[(b&g,y) for b,y in bins if b&g]
            if len(groups)<2 or any(not viable(b,d-1) for b,_ in groups):continue
            groups.sort(key=lambda t:-n(t[0]))
            choices.append((n(groups[0][0]),-len(groups),q,groups))
        for _,_,q,groups in sorted(choices):
            branches={}
            for b,y in groups:
                child=tree(b,d-1)
                if child is None:break
                branches[str(y)]=child
            else:return {'q':q,'by':branches}
        return None
    for depth in range(5,9):
        t=tree((1<<64)-1,depth)
        if t is not None:
            walks=[]
            for s in range(64):
                node=t;path=[]
                while type(node)!=int:
                    q=node['q'];y=m[s][q-4]
                    path.append([q,y]);node=node['by'][str(y)]
                ensure(node==s and len(path)<=depth,'leaf')
                walks.append(path)
            return dict(outliers=[s for s in range(64) if outliers>>s&1],depth=depth,tree=t,paths=walks)
    raise RuntimeError('tree')
if __name__=='__main__':
    from bench import arm
    m=arm()
    print('counting cases',len(lower(m)['ternary_cases']))
    ids=fixed(m)['ids']
    print('classes',len(split(m,ids)),ids,[VOC[q] for q in ids])
    t=adaptive(m)
    print(t['depth'],t['outliers'],t['tree']['q'],Counter(map(len,t['paths'])))
