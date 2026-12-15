"""One more independent material constraint. A bound on curvature cannot be
evaded by uneven radius allocation under the same linear transduction model.
"""
import math
from collections import defaultdict
import numpy as np
from scipy.optimize import brentq
from geometry import DESIGNS,export,axes,q
from channel import READ,LIMIT,profiles
from physics import (DURATION,HORIZON,BASE_WORK,PI,motion_profile,axis_error,height,
                     pitch2,hold,risk_move,TOTAL_B)
from capture import loss
from billing import price,PRICE
B0=height('B11')
LIM_RATE=-math.log1p(-LIMIT)/HORIZON
def coeff(a):return float((q(a)/PI if a.startswith('C') else q(a)-1)**2)
def chord(a):
    t=PI/q(a)
    return math.sin(t)/t if a.startswith('C') else 1.
def layout(d):
    ax=axes(d)
    w=np.array([coeff(z) for z in ax])
    # Choose the simultaneous worst-degree pattern. P3 has the two
    # interchangeable maxima (1,2) and (2,1) on its perimeter.
    patterns=[p for p,f in profiles(d)]
    k=np.mean([p for p in patterns if sum(p)==max(map(sum,patterns))],axis=0)
    return ax,w,k

def lower(d,cap):
    _,w,k=layout(d)
    c=(w@np.log(k/w)-11*B0*cap)/w.sum()
    # Relax all extra constraints, including the total pinning budget.
    # This is also a lower bound if the equality point is not realizable.
    rate=PI*B0*cap/(DURATION*BASE_WORK)*w.sum()*math.exp(c)
    pitch_sq=(np.log(k/w)-c)/(B0*cap)
    assert abs(pitch_sq@w-11)<1.e-10
    return rate,pitch_sq

def audit(d,keep):
    ax,w,k=layout(d)
    nominal=np.array([pitch2(d,a) for a in ax])
    pool=height(d)
    need_spring=max(pool/(B0*nominal))
    need_force=max(pool/(B0*np.sqrt(nominal)))
    threshold=brentq(lambda v:math.log(lower(d,v)[0]/LIM_RATE),.1,2*sum(w)/11)
    lb,s=lower(d,1.)
    if keep:s=nominal
    assert min(s)*B0>=1. and abs(s@w-11)<1e-10
    betas=s*B0
    assert sum(betas)<=TOTAL_B+1.e-9
    rate=PI*betas*np.exp(-betas)/(DURATION*BASE_WORK*s)
    h=max(np.dot(rate,p) for p,_ in profiles(d))
    assert h>=lb*(1.-1.e-10)
    if not keep:assert abs(math.log(h/lb))<1e-10
    stay=-math.expm1(-HORIZON*h)
    def read(noise):
        eps=[axis_error(a,math.sqrt(x*2*READ/11)*chord(a)/noise,b,0.,224)
              for a,x,b in zip(ax,s,betas)]
        vals=[[err[z-1] for z,err in zip(p,eps)] for p,_ in profiles(d)]
        return max(1. if max(pp)>=1. else -math.expm1(sum(math.log1p(-y) for y in pp)) for pp in vals)
    def same(a):
        js=[j for j,z in enumerate(ax) if z==a]
        assert max(s[js])-min(s[js])<=1.e-12
        return float(s[js[0]])
    caploss=max(loss(B0*same(a),BASE_WORK*same(a),two) for a,two in motion_profile(d))
    r=read(.8)
    maximum=brentq(lambda z:read(z)-LIMIT,.01,2.) if read(.01)<LIMIT else 0.
    passed=max(stay,caploss,r)<=LIMIT
    total=''
    if passed:
        v=price(d,eta=.8,mode='fixed')
        cycled=sum(freq*(PRICE['drive']+(2*B0+BASE_WORK)*same(a)/PRICE['efficiency'])
                    for (a,inner),freq in motion_profile(d).items())
        total=sum(v[key] for key in ['read_signal','read_support','comparisons','directional',
                       'control','phase_ref','barrier_support','fixed','standby'])+cycled
    return dict(design=d,allocation='original' if keep else 'retention',weight=float(sum(w)),
        base_peak_force_ratio=float(need_force),base_peak_stiffness_ratio=float(need_spring),
        curvature_floor=threshold,lower_rate=float(lb),pin_total=float(sum(betas)),beta_min=min(betas),
        beta_max=max(betas),hold=stay,noise_limit=maximum,read_08=r,capture=caploss,
        fixed_08_pass=passed,total_08=total,level_spacing=' '.join('%.9f'%v for v in np.sqrt(s)))

def main():
    out=[audit(d,keep) for keep in [True,False] for d in DESIGNS]
    export(out,'results/curvature.csv')
    for row in out:print(row['allocation'],row['design'],row['curvature_floor'],row['hold'],row['noise_limit'],row['fixed_08_pass'],row['total_08'])
if __name__=='__main__':main()
