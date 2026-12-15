"""Attempt to falsify ideal recapture. Overdamped first passage to a minimum.
A cosine potential makes the random threshold exactly a second thermal draw.
This audit is separate from the predeclared nearest-well comparison.
"""
from functools import lru_cache
import math
from pathlib import Path
import numpy as np
from scipy.special import i0e,ndtr,roots_legendre
from scipy.optimize import brentq
from geometry import DESIGNS,export
from channel import LIMIT
from physics import DURATION,PI,thermal,work,height,hold,motion_profile,risk_move
from challenges import first_pass_risk

@lru_cache(None)
def mean_factor(beta,order=120):
    # Supremum of the mean stopping time in units a^2/D. Solve the
    # backward equation on the half interval, reflecting at the saddle.
    r,w=roots_legendre(order)
    s=(r+1)*.5
    x=s[:,None]*.5
    y=x+(.5-x)*s[None,:]
    diff=np.sin(PI*x)**2-np.sin(PI*y)**2
    return float((w*.25)@((np.exp(beta*diff)*(.5-x))@(w*.5)))

def bracket(beta,n=4096):
    # Monotone upper/lower sums over the half-triangle. On diagonal
    # triangles bound the integrand by 1 from above and 0 from below.
    v=beta*np.sin(PI*np.arange(n+1)/(2*n))**2
    low=np.dot(np.cumsum(np.exp(v[:-2])),np.exp(-v[2:]))
    high=np.dot(np.cumsum(np.exp(v[1:-1])),np.exp(-v[1:-1]))+n*.5
    return float(low/(4*n*n)),float(high/(4*n*n))

def floor(beta):
    # One side of the zero-noise capture loss. For u>0, set v=t-1/2.
    # sin^2(pi*v) = 1-sin^2(pi*t). The integration triangle is the
    # same as the one in the backward equation for mean passage time.
    return math.exp(-beta)*mean_factor(beta)/i0e(beta/2)**2

@lru_cache(None)
def offsets(beta,order):
    u,p=thermal(beta,order)
    return (u[:,None]-u[None,:]).ravel(),(p[:,None]*p[None,:]).ravel()
def loss(beta,W,inside,eps=0.,order=128):
    # If already beyond the adjacent minimum count failure. A saturated
    # target endpoint has no further minimum on the outward side.
    z,v=offsets(beta,order)
    sd=math.sqrt(2*(1+eps)/W)
    miss=float(v@ndtr((z-.5-eps)/sd))
    past=(float(v@ndtr((z-.5+eps)/sd)) if inside else 0.)
    return miss+past
def worst(d,beta,drift=0.,scale=1.,order=128):
    return max(loss(beta,work(d,a)*scale,k,t,order) for a,k in motion_profile(d)
               for t in ((drift,-drift) if drift else (0.,)))

def run_one(d,rule):
    b=height(d,rule)
    t0=mean_factor(b)
    low,high=bracket(b)
    assert low<t0<high<.125 and abs(mean_factor(b,240)/t0-1)<1e-10
    f=floor(b)
    sides=1+int(any(inside for a,inside in motion_profile(d)))
    time_ns=max(work(d,a) for a,inside in motion_profile(d))*DURATION*1e9
    base=risk_move(d,b)[1]
    obs=worst(d,b)
    check=worst(d,b,order=252)
    assert abs(obs-check)<max(1e-26,1e-8*obs)
    assert obs>base and obs>f*sides
    allowed=brentq(lambda x:worst(d,b,x)-LIMIT,0.,.49) if obs<LIMIT else None
    scale=None
    late=2**-40
    if hold(d,b)[1]<=LIMIT and f*sides+late<LIMIT:
        def qualify(k):return worst(d,b,scale=k)+late-LIMIT
        scale=1. if qualify(1.)<=0 else brentq(qualify,1,128)
        final=worst(d,b,scale=scale,order=224)+late
        assert final<=LIMIT*(1+1e-6)
    return dict(design=d,rule=rule,beta=b,nearest=base,thermal_capture=obs,
       increase_factor=obs/base,fast_limit=f*sides,drift_limit=allowed,force_to_pass=scale,
       max_mean_ns=t0*time_ns,bounded_mean_ns=high*time_ns,
       window_ns_40=80*high*time_ns,simple_window_ns_40=10*time_ns,
       late_bound=late,total_with_excursions=obs+late+first_pass_risk(d,b))

def main():
    rows=[run_one(d,rule) for rule in ['pin','edge'] for d in DESIGNS]
    export(rows,'results/capture.csv')
    for row in rows[:len(DESIGNS)]:print(row['design'],row['thermal_capture'],row['drift_limit'],row['force_to_pass'],row['window_ns_40'])
    out=[]
    for sides in [1,2]:
        b=brentq(lambda v:floor(v)*sides-LIMIT,10.,35.)
        out.append(dict(harmful_sides=sides,beta_zero_noise=b))
    export(out,'results/capture_min.csv')
if __name__=='__main__':main()
