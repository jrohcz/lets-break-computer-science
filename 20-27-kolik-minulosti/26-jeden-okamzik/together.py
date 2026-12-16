"""E26. Remove exactly the cut after the 11th arriving bit. The two
positions are received together as two unprocessed input levels."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
E25=ROOT.parent/'25-poradi-udalosti'
sys.path.insert(0,str(E25))
from arrive import layout,words,ids_for,NATURAL,bit,load,save,ensure,digest,P,VOC
from orders import OUT as R25
from collections import Counter
import json,struct,zlib
RESULT=ROOT/'results'
TEMP=ROOT/'build'
TWO=10
ORDER=load(R25/'orders.json')['best_sum_at_best_peak']['order']
KINDS={'pair_marked':8,'pair_own':10}

def join():
    ensure(ORDER[10:12]==[7,18] and [VOC[P[i]] for i in ORDER[10:12]]==[' little',' box'],'pair')
    labels,edge,prev,truth=layout(ORDER,words())
    steps=[0,1,2,3,4,5,6,7,8,9,10,12,13,14,15,16,17,18]
    ids=[labels[k] for k in steps]
    branch=[]
    for k in steps:
        if k==11:raise RuntimeError('missing cut')
        if k==10:
            four=[tuple(edge[11][row[a]][b] for a in range(2) for b in range(2)) for row in edge[10]]
            branch.append(four)
        else:
            branch.append([(u,u,v,v) for u,v in edge[k]])
    off=[0]
    for layer in branch:off.append(off[-1]+len(layer))
    return ids,branch,off,truth,steps

def math26():
    ensure(digest(ROOT/'PLAN.md')==(ROOT/'PLAN.sha256').read_text().split()[0],'plan')
    ids,branch,off,truth,steps=join()
    C=memoryview((R25/'cuts.u16').read_bytes()).cast('H')
    minima=[1<<18]*19
    for s,w in enumerate(C):
        k=bin(s).count('1');minima[k]=min(w,minima[k])
    lower=min(minima[9],minima[10])
    lower_sum=sum(minima)-max(minima[1:-1])
    counts=list(map(len,branch))
    ensure(lower==185 and lower_sum==788 and off[-1]==1023 and max(counts)==249,'bounds')
    ensure(128<lower<=max(counts)<=256 and 512<lower_sum<=sum(counts)<=1024,'optimal widths')
    # Direct full response arrays after all retained cuts.
    for j,k in enumerate(steps):
        width=1<<(18-k)
        forms={} if k<18 else {b'\0':0,b'\1':1}
        for v in range(1<<k):
            row=truth[v*width:(v+1)*width]
            x=forms.setdefault(row,len(forms))
            ensure(ids[j][v]==x,'equality by all continuations')
            for n,y in enumerate(branch[j][x]):
                dest=v if k==18 else ((v<<2)|n if k==TWO else (v<<1)|(n>>1))
                ensure(ids[min(17,j+1)][dest]==y,'direct transition')
        ensure(len(forms)==counts[j],'class count')
    original=load(R25/'orders.json')['natural']['classes']
    ensure(original[9:11]==[430,396] and max(original[:9]+original[11:])==252,'natural')
    # If the second input is sampled before it arrives, it is taken as zero.
    # This is a deterministic functional control, not a timing simulation.
    errors=[s for s in range(1<<18) if truth[s]!=truth[s&~(1<<6)]]
    ensure(errors and all(s&(1<<6) for s in errors),'second bit relevance')
    idx=ids_for(ORDER)
    x=min(errors,key=lambda v:(bin(v).count('1'),v))
    negative=dict(misread=len(errors),stream=x,history=idx[x],history_if_low=idx[x&~(1<<6)],
                  right=364 if truth[x] else 284,observed_when_low=364 if truth[x&~(1<<6)] else 284)
    # Find a single context in which all four outcomes of the pair must
    # remain distinct as future functions, if one exists.
    strength=Counter(len(set(row)) for row in branch[TWO])
    p=max(range(len(branch[TWO])),key=lambda j:len(set(branch[TWO][j])))
    sample=ids[TWO].index(p)
    witnesses=[]
    for a in range(4):
        for b in range(a+1,4):
            if branch[TWO][p][a]==branch[TWO][p][b]:continue
            u=((sample<<2)|a)<<6;v=((sample<<2)|b)<<6
            suffix=next(k for k in range(64) if truth[u+k]!=truth[v+k])
            witnesses.append([a,b,suffix,idx[u+suffix],idx[v+suffix]])
    return dict(order=ORDER,positions=ORDER[10:12],received=steps,counts=counts,peak=max(counts),total=sum(counts),
                lower=lower,lower_sum=lower_sum,marked_bits=8,own_bits=10,
                original_without_two_cuts=dict(peak=max(original[:9]+original[11:]),total=sum(original[:9]+original[11:])),
                missing=negative,after_pair={str(k):v for k,v in sorted(strength.items())},
                prefix=sample,classes=list(branch[TWO][p]),different_pairs=witnesses)

if __name__=='__main__':
    data=math26()
    f=RESULT/'proof.json'
    if not f.exists():save(f,data)
    ensure(data==load(f),'proof')
    print(data)
