"""Directed thermal read, capture and storage certificates for variable well shapes.
Uses only Python's standard library. No chip data or fitted error rates.
"""
import json
from fractions import Fraction as F
from pathlib import Path
from circle_bound import B,ceildiv,down,up,series,neg_exp
from line_theorem import PI0,PI1
from envelope import setup,witness_values,root_pair,exponential
from settle import read,motion,EPS,ETA,SPAN,N,probe
from substance import TAU,L,round_up,round_down,layout,upper,lower,rate_lower
from functools import lru_cache

X=F('.8481691282')
A=F(5280,119)
H=F(44,119)

def end_weights(values,both=False):
    lo=[];hi=[]
    for a,b in values:
        c,d=neg_exp(a,b)
        lo.append(c);hi.append(d)
    top=hi[:-1]
    w=top[::-1]+top
    norm=2*sum(lo[1:])
    assert 0<norm<=sum(w)
    if both:
        bottom=lo[1:]
        return w,norm,bottom[::-1]+bottom,sum(w)
    return w,norm

def ramp(t,u):
    # t=pi*sqrt(x). The integrated envelope at unit cap, in normalized
    # distance u in [0,1/2], is nondecreasing both in t and in u.
    s=t*u
    r=t/2-s
    if 2*s<=1:return 50*s*s
    if 2*r<=1:return 25*(t-1)-50*r*r
    return 50*(s-F(1,4))

def ramp_weights(x,k,n):
    t0,t1=root_pair(x)
    a=F(down(PI0*t0),B)
    b=F(up(PI1*t1),B)
    assert a>=2
    return end_weights((down(k*ramp(a,F(i,n))),up(k*ramp(b,F(i,n)))) for i in range(n//2+1))

@lru_cache(None)
def harmonics(n):
    # s=sin^2(pi*u). The third harmonic is sin^2(3*pi*u)=s*(3-4s)^2.
    p0,p1=down(PI0),up(PI1)
    terms=[]
    for i in range(n//2+1):
        xl=p0*i//(2*n);xh=ceildiv(p1*i,2*n)
        s0,s1=series(xl,xh,1);c0,c1=series(xl,xh,0)
        v0=(2*s0*c0)//B
        v1=min(B,ceildiv(2*s1*c1,B))
        terms.append((v0*v0//B,min(B,ceildiv(v1*v1,B))))
    return terms

def harmonic_weights(a0,a1,h0,h1,n,both=False):
    # Endpoints suffice since each possible polynomial increases with s.
    assert 0<h0<=h1 and a1>=a0>81*h1
    def terms():
        al,ah,hl,hh=down(a0),up(a1),down(h0),up(h1)
        for u,v in harmonics(n):
            x=u*(al*B*B-hh*(3*B-4*u)**2)//(B**3)
            y=ceildiv(v*(ah*B*B-hl*(3*B-4*v)**2),B**3)
            yield x,y
    return end_weights(terms(),both)

def row(d,profile,k,span,pin,r,c,h,**details):
    # Independent budgets per mechanism. Aggregate is a union bound, no
    # independence between the two acquisitions or the stages is claimed.
    assert max(r,c,h)<L,(d,k,profile,float(r),float(c),float(h))
    assert 0<pin<=550
    event=2*r+c+h
    return dict(design=d,shape=profile,kappa=float(k),width_eta=float(ETA),pulse_ns=float(span),
                pin_upper=round_up(pin),read_upper=round_up(r),move_upper=round_up(c),
                hold_upper=round_up(h),union_upper=round_up(event),whole_pass=event<L,**details)

def soft(d):
    k=F('.89')
    standard=[(t,n,x,b*k) for t,n,x,b in layout(d)]
    risk=pulse=F()
    for t,n,x,b in standard:
        r,c,e=probe(t,x,b,N)
        pulse=max(pulse,c+e+EPS)
        risk+=r*n
    return row(d,'sine',k,SPAN,550*k,risk,pulse,upper(standard))

def piecewise(d,k,span):
    _,pin,hold=witness_values(d,k)
    risk=pulse=F()
    for t,n,x in setup(d):
        assert x<=span*span
        w,norm=ramp_weights(x,k,N)
        risk+=n*read(t,x,w,norm,ETA)
        c,e=motion(x,w,norm,span)
        pulse=max(pulse,c+e+EPS)
    return row(d,'ramp',k,span,pin,risk,pulse,hold)

def pair(delta,third_delta=None):
    if third_delta is None:third_delta=delta
    a0=A*(1-delta);a1=A*(1+delta)
    h0=H*(1-third_delta);h1=H*(1+third_delta)
    assert a0>81*h1
    assert (a1+3*h1)**2<=2500*X and a1-9*h0<=50*X
    assert a1-h0<=50 and X<=SPAN**2 and 128*X<=11*PI0**2
    pin=(a1+h1)*F(34,3)
    w,norm=harmonic_weights(a0,a1,h0,h1,N)
    p=4*read('C4',X,w,norm,ETA)+read('C8',X,w,norm,ETA)
    c,e=motion(X,w,norm,SPAN)
    # Complementary profile: the product of means is Z^2*exp(beta).
    # At worst use the smaller possible barrier and lower normalization.
    z=F(norm,N*B)
    g=z**2/exponential(a0-h1)[1]
    dt=TAU*X
    hold=5*(1+dt/4)/(dt*(g/4-F(1,8)))
    return row('Mix','third',F(1),SPAN,pin,p,c+e+EPS,hold,
       fundamental_error=float(delta),third_error=float(third_delta),
       slope_factor=float((a1+3*h1)/(50*root_pair(X)[0])),
       curvature_factor=float((a1-9*h0)/(50*X)),beta_min=float(a0-h1),beta_max=float(a1-h0))

def calculate():
    sine=lower(10*rate_lower(X,50*X))
    assert sine>L
    examples=[soft('B11'),soft('C4'),piecewise('Mix',F('.89764'),SPAN),
        piecewise('P3',F('1.06830'),F('.86')),
        piecewise('Mix',F('.902'),SPAN),piecewise('P3',F('1.08'),F('.86')),
        pair(F(0)),pair(F('.01')),pair(F(0),F('.30'))]
    assert [r['whole_pass'] for r in examples]==[True,True,False,False,True,True,True,True,True]
    return dict(samples=N,reference_x=str(X),amplitudes=[str(A),str(-H)],
                sine_equal_spacing_lower=round_down(sine),cases=examples)
if __name__=='__main__':
    data=calculate()
    print(data['sine_equal_spacing_lower'])
    for r in data['cases']:print(r)
    Path('results/wave.json').write_text(json.dumps(data,indent=2)+'\n')
