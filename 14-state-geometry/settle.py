"""Directed interval checks of read + pulse for the four material witnesses.
No floats in any inequality. Integer convolution turns the double sum
for thermal capture into one integer square, with a proof of no carries.
"""
import json
from pathlib import Path
from math import isqrt
from fractions import Fraction as F
from functools import lru_cache
from circle_bound import B,SQ,series,neg_exp,down,up,ceildiv,normal_hi
from line_theorem import PI0,PI1,MEAN
from substance import layout,round_up,L

SPAN=F('1.12')   # duration in ns
ETA=F('.70')     # noise standard deviation / reference
N=2048            # bins over one full pitch
EPS=F(1,2**40)

def sqfloor(x):
    return isqrt(x.numerator*B*B//x.denominator)

def exponential(x):
    # exp(-x) in [0,1], clip exponent argument at 100 for an upper bound
    return neg_exp(min(100*B,x),min(100*B,x))[1]

@lru_cache(None)
def Q(z):
    if z<0:return B
    if z>=14*B:return normal_hi(14*B)
    return normal_hi(z)

def weights(beta,n):
    # Equilibrium weight is monotone on each half. Left and right
    # endpoints of each interval suffice for rigorous integration.
    p0,p1=down(PI0),up(PI1)
    wlo=[];whi=[]
    for i in range(n//2+1):
        xl=p0*i//(2*n);xh=ceildiv(p1*i,2*n)
        s0,s1=series(xl,xh,1);c0,c1=series(xl,xh,0)
        v0=(2*s0*c0)//B
        v1=ceildiv(2*s1*c1,B)
        l,h=neg_exp(down(beta)*v0*v0//(B*B),ceildiv(up(beta)*v1*v1,B*B))
        wlo.append(l);whi.append(h)
    norm=2*sum(wlo[1:])
    w=whi[:-1]
    full=w[::-1]+w
    assert len(full)==n and 0<norm<=sum(full)<=n*B
    return full,norm

def convolution(w):
    # The coefficient at j is sum_{i+k=j} w_i w_k.
    n=len(w)
    assert n*B*B<1<<256
    v=int.from_bytes(b''.join(t.to_bytes(32,'little') for t in w),'little')
    a=(v*v).to_bytes(32*(2*n-1),'little')
    out=[int.from_bytes(a[j:j+32],'little') for j in range(0,len(a),32)]
    assert sum(out)==sum(w)**2 and out==out[::-1]
    for j in (0,1,n//2,n-1,3*n//2,2*n-2):
        assert out[j]==sum(t*w[j-i] for i,t in enumerate(w) if 0<=j-i<n)
    return out

def read(t,x,w,norm,eta):
    # Bound any sign decision by the nearer boundary using |u|.
    n=len(w);q=int(t[1:])
    amp=sqfloor(MEAN*x/eta**2)
    total=0
    p0,p1=down(PI0),up(PI1)
    for i in range(n//2):
        v=n-2*i-2
        if t[0]=='C':
            sn=series(p0*v//(q*n),ceildiv(p1*v,q*n),1)[0]
            z=amp*q*sn//p1
        else:z=amp*v//n
        total+=w[n//2+i]*Q(z)
    sides=1 if t=='P2' else 2
    return F(2*sides*total,B*norm)

def motion(x,w,norm,span):
    # Two bad sides even at a closed end. This is pessimistic for P2.
    n=len(w)
    W=800*x/span
    inv=sqfloor(W/2)
    conv=convolution(w)
    # Narrowing the argument increases the upper tail. If negative,
    # use 1, so only nonnegative arguments require directed rounding.
    acc=sum(v*Q(inv*(3*n-2*j-4)//(2*n)) for j,v in enumerate(conv))
    capture=F(2*acc,norm*norm*B)
    extra=0
    for i,h in enumerate(w):
        z=inv*(n-i-1)//n
        # Forward crossing is bounded by the Gaussian terminal tail
        # plus phi(z)/(2/sigma) using Mills' elementary upper bound.
        phi=ceildiv(exponential(z*z//(2*B))*B,SQ)
        overshoot=Q(z)+ceildiv(phi*B,2*inv)
        # Backwards excursion has drift -1. Distance >= i/n.
        backward=Q(inv)+exponential(down(W)*i//n)
        extra+=h*(Q(z)+overshoot+backward)
    excursion=F(extra,norm*B)
    return capture,excursion

@lru_cache(None)
def probe(t,x,b,n):
    w,norm=weights(b,n)
    r=read(t,x,w,norm,ETA)
    c,e=motion(x,w,norm,SPAN)
    return r,c,e

def calculate(n):
    rows=[]
    for d in ('B11','C4','Mix','P3'):
        worst=F()
        readout=F()
        detail=[]
        for t,count,x,b in layout(d):
            r,c,e=probe(t,x,b,n)
            readout+=count*r
            worst=max(worst,c+e+EPS)
            detail.append(dict(medium=t,read=round_up(r),capture=round_up(c),extra=round_up(e)))
        rows.append(dict(design=d,read=round_up(readout),move=round_up(worst),detail=detail))
        assert readout<L and worst<L,(d,float(readout),float(worst))
    return dict(eta=str(ETA),pulse_ns=str(SPAN),bins=n,unit=str(B),cases=rows)

if __name__=='__main__':
    data=calculate(N)
    print(data)
    Path('results/settle.json').write_text(json.dumps(data,indent=2)+'\n')
