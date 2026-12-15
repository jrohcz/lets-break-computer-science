"""Credit alternative positions that give the same entire future.
Bayes control uses the recorded quantized readout only and the stated prior.
"""
import numpy as np
from scipy.special import ndtr
from pathlib import Path
from relief import select,label,pattern
from geometry import rotate,export
from channel import READ,weight
from physics import thermal, height, read_error

def line(n,b,t):
    # Position in units of one pitch. Physical output saturates at either rail.
    u,p=thermal(b,480)
    centers=np.clip(np.arange(n)[:,None]+u,0,n-1)
    cuts=np.arange(n-1)+.5
    cdf=(ndtr(2*t*(cuts[None,:,None]-centers[:,None,:]))@p)
    T=np.diff(cdf,axis=1,prepend=0.,append=1.)
    assert T.min()>-1.e-13 and np.allclose(T.sum(axis=1),1)
    return np.maximum(T,0.)

def exact(eta):
    # Uniform agenda. Within each, uniform over the reachable representatives.
    active=[0]
    for i in active:
        for tick in (0,1):
            t=select(i,tick)
            if t not in active:active.append(t)
    assert len(active)==255
    s=(2*READ/weight('Relief'))**.5/eta
    beta=height('Relief')
    A=line(16,beta,s)
    B=line(2,beta,s)
    plane=np.kron(A,A)
    marks=B
    for _ in range(6):marks=np.kron(marks,B)
    # Collapse the two-dimensional positions into just the 16 different
    # (phase,mark) labels. Keep outputs at all 256 positions.
    positions={(p,h):[i for i in active if label(i)==(p,h)]
               for p in range(8) for h in range(2)}
    sums={k:plane[v].sum(axis=0) for k,v in positions.items()}
    norm={k:len(v) for k,v in positions.items()}
    observed=np.array([[pattern((k,z)) for z in range(128)] for k in range(256)])
    mass=np.zeros((256,128))
    maximum=mass.copy();busy=mass.copy()
    ordinary=np.zeros(256)
    ordinary_now=np.zeros(256)
    for x in range(256):
        count=0
        L=np.zeros_like(mass)
        for p in range(8):
            w=rotate(x,-p)
            k=p,w>>7
            count+=norm[k]
            L+=sums[k][:,None]*marks[w%128][None,:]
        L/=count
        assert abs(L.sum()-1)<1e-10
        mass+=L/256
        if x&1:busy+=L/256
        np.maximum(maximum,L/256,out=maximum)
        ordinary[x]=1.-L[observed==x].sum()
        ordinary_now[x]=1.-L[(observed%2)==(x%2)].sum()
    assert abs(mass.sum()-1)<1e-12
    bayes=1.-maximum.sum()
    bayes_busy=np.minimum(busy,mass-busy).sum()
    assert bayes<=ordinary.mean()+1e-10
    assert bayes_busy<=ordinary_now.mean()+1e-10
    # Exact risk of failing to recover the full physical position, same prior.
    retain=np.diag(plane)*B[0,0]**7
    physsuccess=0.
    for x in range(256):
        available=[i for i in active if label(i)[1]==(rotate(x,-label(i)[0])>>7)]
        physsuccess+=retain[available].mean()/256
    assert abs((1-min(retain[active]))-read_error('Relief',beta,eta)[1])<1e-12
    return dict(eta=eta,worst_pose=1-min(retain[active]),mean_pose=1-physsuccess,
                mean_agenda=ordinary.mean(),worst_agenda=ordinary.max(),mean_busy=ordinary_now.mean(),
                best_quantized_agenda=bayes,best_quantized_busy=bayes_busy)

if __name__=='__main__':
    rows=[exact(e) for e in (.5,.8,1.,1.25)]
    export(rows,'results/aliases.csv')
    print(Path('results/aliases.csv').read_text())
