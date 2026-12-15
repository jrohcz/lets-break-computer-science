"""One fixed observation of clock, optional target, then actual answer.
Same material and 1.571 ns ceiling as duel.py. No stored history outside
the medium. A paid temporary phase latch is cleared at the command boundary.
"""
from pathlib import Path
import math,csv
from functools import lru_cache
import numpy as np
from scipy.special import ndtr
from scipy.optimize import brentq
from geometry import export
from physics import thermal,BASE_WORK,TOTAL_B
from strict import BETA,M
from channel import READ,LIMIT,KT
from passage import bracket,union,EPS
from capture import loss
from challenges import first_pass
from billing import PRICE
from local_cost import MORE
from duel import PULSE
from focus import wire,VARIANTS


with open('results/focus_logic.csv') as source:
    META={r['design']:{k:float(v) for k,v in r.items() if k!='design'} for r in csv.DictReader(source)}

PITCH={'B':1.,'Q':math.pi/math.sqrt(8),'A':PULSE,'R':PULSE}
PASSES={'B':1,'Q':4,'A':1,'R':2}
# Max one-direction outcome in a queried coordinate. Two-sided Q data
# before an edit are jointly observed, so use the conditional union.
@lru_cache(None)
def error_set(b,eta,deg):
    u,p=thermal(b,224)
    x=M/eta
    y=math.radians(deg)
    t=math.pi*u/2+y
    e1=ndtr(-x*(np.cos(t)-np.sin(t)))
    e2=ndtr(-x*(np.cos(t)+np.sin(t)))
    one=float(p@ndtr(-x*(1-2*np.maximum(u,0))))
    ring=float(p@ndtr(-x*np.cos(2*t-y)))
    return dict(B=one,A=ring,R=ring,Q=float(p@(e1+e2-e1*e2)),single=max(float(p@e1),float(p@e2)))

def risk(key,b,eta,deg):
    a,d=key
    e=error_set(b,eta,deg)
    src=[e['Q'],e['B']] if d=='Q' else [e[d]]*3
    before=union(src+([e[a]] if a!='R' else []))
    after=e['single' if a=='Q' else a]
    return before,after

@lru_cache(None)
def cutoff(key,b,deg):
    f=lambda eta:max(risk(key,b,eta,deg))-LIMIT
    return brentq(f,.05,2.) if f(.05)<0 else 0.

def storage(ax,b):
    s=[PITCH[k]**2 for k in ax]
    neighbors=[2 if k in ('R','Q') else 1 for k in ax]
    hi=bracket(s,np.full(len(ax),b),np.asarray(neighbors))[3]
    return union(hi)

@lru_cache(None)
def pulse(k,b,lam):
    w=BASE_WORK*PITCH[k]**2/PULSE
    inner=k in ('R','Q')
    risk=loss(b,w,inner)+first_pass(b,w,inner,0.)+EPS
    cost=PRICE['drive']+(w+2*b*(1+lam*(PASSES[k]-1)))/PRICE['efficiency']
    return cost,risk

def geometry(key):
    return (
        [key[0]]*(4 if key[0]=='Q' else 8)+(['Q','B'] if key[1]=='Q' else [key[1]]*3))

def cost(key,eta=1.,lam=1/3,deg=0.,phase_price=1000.,adaptive=False,variant=None):
    a,d=key
    ax=geometry(key)
    assert sum(2 if k=='Q' else 1 for k in ax)==11
    m=len(ax)
    L=sum(PASSES[k] for k in ax)
    b=min(BETA,TOTAL_B/(m+lam*(L-m)))
    assert min(PITCH[k] for k in ax)>=1 and max(PITCH[k] for k in ax)<=PULSE
    bound=storage(ax,b)
    ceiling=cutoff(key,b,deg)
    r=(eta/ceiling)**2 if adaptive and ceiling and bound<=LIMIT else 1.
    first,last=risk(key,b,eta/r**.5,deg)
    # Poses use independent thermal displacement across participating media.
    # No independence needed between the two acquisitions.
    short=int(variant['clock_straight_steps']) if variant and d=='Q' else 2
    tick=(['Q']*(8-short)+['B']*short) if d=='Q' else [d]*8
    events=[pulse(k,b,lam) for k in [a]*64+tick]
    drive=sum(v[0] for v in events)/72.
    failure=max(v[1] for v in events)
    ok=max(first,last,bound,failure)<=LIMIT*(1+1e-6)
    logic=META[wire(key)]
    if variant:
        assert variant['design']==wire(key)
        logic={**logic,**{k:float(variant[k]) for k in ('avg_loaded','actuators','packed','lut4')}}
    # Three orientation polarities on arrival. One after the pulse.
    # Pay full peak amplitude even when taking only one projection of Q.
    count=4+(8/9)*dict(B=1,A=1,Q=2,R=0)[a]
    signal=READ/11*(count+int(a=='Q'))
    c=PRICE
    charges=dict(meter=(signal+count*c['sample'])*r,decision=count*c['threshold'],
        directions=logic['actuators']*(c['direction']+c['latch']),
        temporary=3*c['latch'],selection=logic['selectors']*MORE['enable']+MORE['two_stage'],
        logic=logic['packed']*c['fabric']+logic['avg_loaded']*c['net'],
        references=phase_price*sum(k!='B' for k in ax),
        support=c['common']+L*c['edge_reserve'],motion=drive)
    nominal=sum(charges.values())
    temp=3+int(logic['actuators'])
    reserve=max(0.,LIMIT-first-last-bound-failure)
    return dict(design=key,controller=wire(key),eta=eta,lam=lam,deg=deg,adaptive=adaptive,
        units=m,passes=L,beta=b,exposure=r,eta_limit=ceiling,phase_read=first,
        final_read=last,temporary_channels=temp,one_latch_reserve=reserve/temp,
        saddle=bound,pulse=failure,union=first+last+bound+failure,
        thresholds_used=count,installed=11,reference_price=phase_price,
        **charges,ok=ok,nominal=nominal,total=nominal if ok else '')

def frontier(group):
    # All qualifying designs have constant cost up to their individual threshold.
    eligible=[v for v in group if max(v['saddle'],v['pulse'])<=LIMIT]
    out=[]
    prev=0.
    while eligible:
        w=min(eligible,key=lambda v:v['nominal'])
        out.append(dict(lam=w['lam'],deg=w['deg'],eta_lo=prev,eta_hi=w['eta_limit'],
                    winner=w['design'],cost=w['nominal']))
        prev=w['eta_limit']
        eligible=[v for v in eligible if v['eta_limit']>prev+1.e-10]
    return out

def main():
    rows=[];ranges=[];gaps=[]
    for lam in [0.,1/3,1.]:
        for deg in [0.,1.1,4.]:
            for adaptive in [False,True]:
                for eta in [.8,1.,1.02,1.04]:
                    group=[cost(k,eta,lam,deg,adaptive=adaptive) for k in VARIANTS]
                    rows+=group
                    if eta==1 and not adaptive:ranges+=frontier(group)
                    items=sorted((r['total'],r['design']) for r in group if r['ok'])
                    if len(items)<2:continue
                    a,z=items[:2]
                    diff=z[0]-a[0]
                    gaps.append(dict(lam=lam,deg=deg,adaptive=adaptive,eta=eta,winner=a[1],
                        runner=z[1],gap_kBT=diff,gap_J=KT*diff,gain=diff/z[0]))
                    if not deg and not adaptive:print(lam,eta,items[:4])
    export(rows,'results/focus.csv')
    export(ranges,'results/focus_frontiers.csv')
    export(gaps,'results/focus_cross.csv')
    for d,key in [('B11','BB'),('C4','QQ'),('Arc11','AA'),('Ring11','RR')]:
        from duel import bill
        for lam in [0.,1/3,1.]:
            y=cost(key,lam=lam)
            z=bill(d,lam=lam)
            # Same material, pulse, storage. No stop on uniform agendas.
            assert abs(y['saddle']-z['saddle_hi'])<1.e-16
            assert abs(y['pulse']-z['pulse'])<1.e-16
            # Only time steps at uniform agendas are extra, so use the
            # clock mix (the average mark drive differs on QQ).
            b=y['beta']
            tick_fee=pulse(key[1],b,lam)[0]
            if key=='QQ':tick_fee=(3*tick_fee+pulse('B',b,lam)[0])/4
            assert abs(y['motion']-tick_fee/1152-z['push'])<1.e-8
            assert abs(y['beta']-z['beta'])<1.e-12
            assert max(y['phase_read'],y['final_read']) <= z['read']
    for k in VARIANTS:
        print(k,{j:cost(k)[j] for j in ('beta','phase_read','final_read','eta_limit','saddle','total')})
if __name__=='__main__':main()
