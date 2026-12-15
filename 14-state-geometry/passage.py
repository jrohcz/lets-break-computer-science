"""Finite-time escape brackets without a Poisson assumption.
1-D overdamped diffusion, cosine wells, initially thermal in its starting well.
Includes a convex tangent certificate for the best spacing on a fixed budget.
"""
import math
import numpy as np
from scipy.special import i0e,i1e
from scipy.optimize import brentq
from channel import LIMIT
from physics import HORIZON,DURATION,BASE_WORK,height,pitch2,hold
from elastic import layout,B0
from geometry import DESIGNS,export

T=HORIZON
TAU=BASE_WORK*DURATION
TMAX=11*TAU
EPS=2.**-40
LOGTARGET=-math.log1p(-LIMIT)
def inverse(x,beta):
    # 1/(tau * I0(beta/2)^2), tau = a^2/D.
    return np.exp(-beta)/(TAU*x*i0e(beta*.5)**2)

def bracket(x,beta,degree):
    x=np.array(x)
    f=inverse(x,beta)
    dt=x*TAU
    u=degree*f
    # Mean lifetime maximum until the first saddle is tau*I0^2/(2k)
    # minus a correction between 0 and tau/8. The lower bound omits it.
    def slow(h):
        return np.maximum(0.,2*u*(h-dt/4.)/(1+2*u*h))
    saddle_lo=slow(T)
    upper_denom=1-u*dt/4.
    saddle_hi=np.where(upper_denom>0,np.minimum(1.,2*u*(T+dt/4.)/upper_denom),1.)
    # After reaching the saddle, probability 1/2 of reaching the far
    # minimum first. More than ten tau to reach either has probability <=2^-40.
    min_lo=(.5-EPS)*slow(T-10*dt)
    min_hi=np.minimum(1.,u*(T+dt/4.))
    assert np.min(min_hi-min_lo)>=0 and np.min(saddle_hi-saddle_lo)>=0
    return min_lo,min_hi,saddle_lo,saddle_hi

def union(probs):
    return -math.expm1(sum(math.log1p(-min(z,1.)) for z in probs)) if max(probs)<1 else 1.

def system(d,x,beta):
    from channel import profiles
    # Harmful sides per state. Maximize over physically attainable patterns.
    bounds=np.array([[union(line) for line in bracket(x,beta,np.array(p))] for p,_ in profiles(d)])
    return np.max(bounds,axis=0)

def all_layouts(d,cap):
    """Minimum of sum(k_i * f(x_i)), ignoring other possible constraints.
    Geometries here have one or two groups. Use a tangent certificate rather
    than trust the root finder to have located a true minimum."""
    ax,w,k=layout(d)
    scale=B0*cap
    vals=sorted(set(zip(w,k)))
    assert 1<=len(vals)<=2
    s=np.full(len(ax),11/w.sum())
    if len(vals)==2:
        mask=(w==vals[0][0])&(k==vals[0][1])
        def log_grad(t,spec):
            weight,n=spec
            beta=scale*t
            z=beta/2.
            return (math.log(n/weight)-beta-math.log(TAU*t)-2*math.log(i0e(z))
                       +math.log(1./t+scale*i1e(z)/i0e(z)))
        left=w[mask].sum()
        right=w[~mask].sum()
        alt=lambda v:(11.-left*v)/right
        g=lambda v:log_grad(v,vals[0])-log_grad(alt(v),vals[1])
        t=brentq(g,1e-8/left,(11.-1e-8)/left,xtol=1.e-15)
        s[mask]=t;s[~mask]=alt(t)
    z=scale*s*.5
    f=inverse(s,scale*s)
    slope=-f*(1./s+scale*i1e(z)/i0e(z))
    lower=k@(f-s*slope)+11*min(k*slope/w)
    achieved=k@f
    assert abs(s@w-11)<1.e-10 and min(s)>0
    if achieved>1.e-230:assert abs(lower/achieved-1)<1.e-8
    return s,float(lower),float(achieved)

def necessary_rate(event):
    a=2*(T-TMAX/4) if event=='saddle' else (1-2*EPS)*(T-10.25*TMAX)
    return LOGTARGET/(a-2*T*LIMIT)

def limits(d,event):
    _,w,_=layout(d)
    lo,hi=.15*sum(w)/11,1.9*sum(w)/11
    rate=necessary_rate(event)
    lower=brentq(lambda cap:all_layouts(d,cap)[1]/rate-1,lo,hi,xtol=1e-13)
    def max_loss(v):
        x=all_layouts(d,v)[0]
        return system(d,x,B0*v*x)[1 if event=='minimum' else 3]
    upper=brentq(lambda v:max_loss(v)/LIMIT-1,lo,hi,xtol=1e-13)
    s=all_layouts(d,upper)[0]
    assert lower<=upper and sum(B0*upper*s)<=550.
    return dict(design=d,event=event,lower_cap=lower,sufficient_cap=upper,
               interval=upper-lower,total_beta=float(sum(B0*upper*s)),
               allowed_rate=rate,required_peak_force=upper*math.sqrt(max(s)))

def main():
    certs=[]
    rows=[]
    for d in DESIGNS:
        ax,w,k=layout(d)
        orig=np.array([pitch2(d,a) for a in ax])
        for event in ('minimum','saddle'):
            certs.append(limits(d,event))
        best,low,at=all_layouts(d,1.)
        assert at>=low*(1.-1.e-9)
        for tag in ['pin','edge','same_spring','balanced']:
            s=orig if tag!='balanced' else best
            beta=np.full_like(s,height(d,tag)) if tag in ('pin','edge') else B0*s
            vals=system(d,s,beta)
            old=hold(d,height(d,tag))[1] if tag in ('pin','edge') else ''
            rows.append(dict(design=d,rule=tag,kramers=old,minimum_lo=vals[0],minimum_hi=vals[1],
                        saddle_lo=vals[2],saddle_hi=vals[3],rate_lower=low,rate_at_witness=at,
                        min_beta=min(beta),max_beta=max(beta),sum_beta=sum(beta),
                        peak_slope_ratio=max(beta/(B0*np.sqrt(s))),peak_spring_ratio=max(beta/(B0*s)),
                        pitch2=' '.join('%.14g'%t for t in s)))
    export(rows,'results/passage.csv')
    export(certs,'results/material_limits.csv')
    for r in certs:
        print(r['design'],r['event'],'%.9f .. %.9f'%(r['lower_cap'],r['sufficient_cap']))

if __name__=='__main__':main()
