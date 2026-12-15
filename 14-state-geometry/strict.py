"""Equal total signal window, height, slope, curvature, working time and force
caps. B11 may redistribute its window and change the shape of each symmetric
well. No arbitrary electronic exchange rate enters the one-read comparison.
"""
import math,json
from pathlib import Path
import numpy as np
from scipy.special import ndtr,ndtri,roots_legendre
from scipy.optimize import brentq
from geometry import axes,export
from channel import READ,LIMIT,barriers,KT
from physics import (DURATION,read_error,motion_profile,
                       max_noise,work,angle_limit,pitch2)
from passage import system,EPS
from capture import loss,bracket
from challenges import first_pass
from billing import price,PRICE
BETA=50.
K=2*math.pi**2*BETA
M=math.sqrt(2*READ/11)
G=2*M/math.sqrt(K)
CUT=10.
LAM=1/3
STRETCH=math.pi/(2*math.sqrt(2))
def total_one(x,n):return -math.expm1(n*math.log1p(-x))
def lower_binary(noise):
    # A curvature-limited well is flatter than the comparison Gaussian.
    # Condition it further on |Z| <=10 for a valid common lower bound.
    assert -ndtri(LIMIT)*noise>CUT*G
    x,w=roots_legendre(160)
    z=CUT*(1.+x)/2.
    w*=np.exp(-.5*z*z)
    end=.5*(ndtr(-M/noise)+w@ndtr((G*z-M)/noise)/w.sum())
    return total_one(end,11)
def conditional(name,x,noise):
    if name=='relaxed':return .5*(ndtr(-M/noise)+ndtr((G*x-M)/noise))
    if name=='P2':return .5*(ndtr(-M/noise)+ndtr(-M*(1-2*x)/noise))
    a=math.pi*x/2.
    return ndtr(-M*(np.cos(a)-np.sin(a))/noise),ndtr(-M*(np.cos(a)+np.sin(a))/noise)
def intervals(name,noise,order=2**17):
    # Monotone sums on each interval. This bounds discretization, not
    # last-bit roundoff of special functions.
    x=np.linspace(0.,CUT if name=='relaxed' else .5,order+1)
    w=np.exp(-.5*x*x) if name=='relaxed' else np.exp(-BETA*np.sin(np.pi*x)**2)
    if name=='C4':
        a,b=conditional(name,x,noise)
        assert np.all(np.diff(a)>=0) and np.all(np.diff(b)<=0)
        low=a[:-1]+b[1:]-a[:-1]*b[1:]
        high=a[1:]+b[:-1]-a[1:]*b[:-1]
    else:
        f=conditional(name,x,noise)
        low,high=f[:-1],f[1:]
    return (float(w[1:]@low/w[:-1].sum()),float(w[:-1]@high/w[1:].sum()))
def compare(noise):
    x=intervals('relaxed',noise)
    y=intervals('P2',noise)
    z=intervals('C4',noise)
    a=[total_one(u,11) for u in x]
    b=[total_one(u,11) for u in y]
    c=[-math.expm1(math.log1p(-u)+5*math.log1p(-v)) for u,v in zip(y,z)]
    exact=lower_binary(noise),read_error('B11',BETA,noise)[1],read_error('C4',BETA,noise)[1]
    for bounds,value in zip([a,b,c],exact):assert bounds[0]<=value<=bounds[1]
    return dict(eta=noise,any_B11_floor=exact[0],B11=exact[1],C4=exact[2],
                relaxed_lower=a[0],relaxed_upper=a[1],B11_lower=b[0],B11_upper=b[1],
                C4_lower=c[0],C4_upper=c[1])

def priced(d,eta,adaptive):
    # Assign 50 kBT to EVERY minimum in the sense of barrier height.
    # Charge lambda=1/3 in both the total resources and actuation costs.
    # Common pulse duration permits identical peak force ceilings.
    v=price(d,lam=LAM,eta=eta,mode='continuous' if adaptive else 'fixed')
    assert abs(v['beta']-BETA)<1.e-10
    ax=axes(d)
    s=np.array([pitch2(d,a) for a in ax])
    beta=np.full(len(ax),BETA)
    assert min(s)>=1-1.e-12
    vals=system(d,s,beta)
    pulses=motion_profile(d)
    W=lambda a:work(d,a)/STRETCH
    assert max(np.sqrt(s)/STRETCH)<1+1e-12
    wait_ns=80*max(work(d,a) for a in ax)*DURATION*1e9*bracket(BETA)[1]
    end=max(loss(BETA,W(a),both) for a,both in pulses)
    hit=max(first_pass(BETA,W(a),both,0.) for a,both in pulses)
    adjusted=v['drive']+sum(freq*(W(a)-work(d,a))/PRICE['efficiency'] for (a,k),freq in pulses.items())
    total=sum(v[k] for k in ('read_signal','read_support','comparisons','directional','control','phase_ref','barrier_support','fixed','standby'))+adjusted
    assert v['pulse_scale']==1.
    qualifies=max(v['read_p'],vals[3],end+hit+EPS)<=LIMIT*(1+1e-6)
    return dict(design=d,eta=eta,adaptive=adaptive,exposure=v['exposure'],power_pool=sum(BETA*(1+LAM*(barriers(a)-1)) for a in ax),
                force_ratio=max(np.sqrt(s)/STRETCH),pulse_ns=STRETCH,max_work=max(map(W,ax)),
                capture_ns_bound=wait_ns,read=v['read_p'],minima_hi=vals[1],saddle_hi=vals[3],
                thermal_capture=end,failed_or_late=end+hit+EPS,passes=qualifies,
                signal_plus_front=v['read_signal']+v['read_support']+v['comparisons'],
                control=v['control'],direction=v['directional'],motion=adjusted,
                support=v['phase_ref']+v['barrier_support']+v['fixed']+v['standby'],
                nominal_cost=total,total_if_pass=total if qualifies else '')

def main():
    relaxed=brentq(lambda y:lower_binary(y)-LIMIT,.9,1.1)
    b=max_noise('B11',BETA)
    c=max_noise('C4',BETA)
    assert b<relaxed<1<c
    rows=[compare(x) for x in [.9,.98,b,relaxed,.99,1.,1.005,c,1.01,1.05]]
    export(rows,'results/strict_read.csv')
    cert=compare(1.)
    assert cert['relaxed_lower']>LIMIT>cert['C4_upper']
    costs=[priced(d,eta,adaptive) for eta in (.8,1.) for adaptive in (False,True) for d in ('B11','C4')]
    export(costs,'results/strict_bill.csv')
    extra=costs[0]['nominal_cost']-costs[1]['nominal_cost']
    tuned=costs[6]['nominal_cost']-costs[7]['nominal_cost']
    detail=dict(mean=M,curvature=K,cutoff=CUT,spread=G,binary_sine=b,binary_upper=relaxed,
                C4_sine=c,C4_angle_deg=angle_limit('C4',BETA),extra_08=extra,
                advantage_08=extra/costs[0]['nominal_cost'],extra_adapt_1=tuned,
                advantage_adapt_1=tuned/costs[6]['nominal_cost'],energy_extra_J=tuned*KT)
    Path('results/strict.json').write_text(json.dumps(detail,indent=2)+'\n')
    print(detail);print(cert)
if __name__=='__main__':main()
