"""Transparent conditional budget, kBT at 300 K. All transducer and logic
prices are scenario parameters; none is a measured FPGA energy.
"""
import json,csv,math
from pathlib import Path
import numpy as np
from scipy.optimize import brentq
from scipy.special import ndtr
from geometry import DESIGNS, axes, export
from channel import READ, LIMIT, KT, sample, barriers, errors
from physics import (height,hold,barrier_min,read_error,risk_move,motion_profile,
                     work,thermal,max_noise,angle_limit,rescale,TOTAL_B,DURATION,PI)

# Screen all results against a physically integrated binary challenger
# as well. A fraction of its support energy is credited, not removed secretly.
PRICE=dict(sample=5000.,threshold=2000.,direction=700.,fabric=50.,net=500.,
           latch=300.,drive=2500.,common=20000.,phase=1000.,efficiency=.25,
           edge_reserve=10.,standby=0.)
with open('results/logic.csv') as f:
    LOGIC={r['design']:{k:float(v) for k,v in r.items() if k!='design'} for r in csv.DictReader(f)}

def beta_of(d,lam):
    a=axes(d)
    return TOTAL_B/(len(a)+lam*(sum(map(barriers,a))-len(a)))
def price(d,lam=0.,eta=1.,angle=0.,rho=0.,duration=0.,costs=None,mode='continuous',derate=0.,credit=0.,reserve=1.):
    # Two acquisitions and two full read/decision paths per command:
    # old pose before motion, fresh output afterward. The accepted event is
    # captured before motion. No actuator responds to feedback mid-pulse.
    c=PRICE if costs is None else {**PRICE,**costs}
    ax=axes(d)
    m=len(ax)
    rings=sum(a.startswith('C') for a in ax)
    beta=beta_of(d,lam)*(1-derate)
    # Even if the reference is poor, the full target must be met.
    limit=max_noise(d,beta,angle,LIMIT/reserve)
    den=(limit/eta)**2-rho
    exposure=(1-rho)/den if den>0 else math.inf
    if mode=='integer' and math.isfinite(exposure):exposure=max(1,math.ceil(exposure-1e-12))
    if mode=='fixed':exposure=1.
    # Common fixed nominal pulse for all. Optional timed driver pre-emphasis
    # shortens the pulse inversely and increases force by the same factor.
    k=rescale(d,beta,duration) if mode!='fixed' else 1.
    finite=math.isfinite(exposure) and math.isfinite(k)
    stored=hold(d,beta)[1]
    obs=read_error(d,beta,eta*math.sqrt(rho+(1-rho)/exposure),angle)[1] if finite else 1.
    act=risk_move(d,beta,duration,k)[1] if finite else 1.
    ok=finite and max(stored,obs,act)<=LIMIT*(1+1e-6)
    r=LOGIC[d]
    weighted=motion_profile(d)
    movement=sum(weighted.values())
    drive=sum(f*work(d,a)*k for (a,_),f in weighted.items())
    # Energy when emulating a homogeneous budget per saddle vs an island
    # is also charged at the active element for a full release and recapture.
    pins=sum(2*beta*(1+lam*(barriers(a)-1))*f for (a,_),f in weighted.items())
    item={}
    item['read_signal']=2*READ*exposure
    item['read_support']=2*exposure*sum(map(sample,ax))*c['sample']
    item['comparisons']=2*r['sensors']*c['threshold']
    item['directional']=r['actuators']*(c['direction']+c['latch'])
    item['control']=c['fabric']*r['packed']+c['net']*r['avg_loaded']
    item['drive']=movement*c['drive']+(pins+drive)/c['efficiency']
    item['phase_ref']=rings*c['phase']
    item['barrier_support']=sum(map(barriers,ax))*c['edge_reserve']
    item['fixed']=c['common']
    item['standby']=m*c['standby']
    item['credit']=-credit if d=='B11' else 0.
    total=sum(item.values())
    return dict(design=d,lam=lam,eta=eta,degrees=angle,mode=mode,beta=beta,
                exposure=exposure,pulse_scale=k,hold_p=stored,read_p=obs,move_p=act,
                qualifies=ok,**item,total=total if ok else '',fJ=total*KT*1e15 if ok else '')

def change_points():
    out={}
    base=price('B11')
    ring=price('C4')
    assert base['qualifies'] and ring['qualifies']
    gap=base['total']-ring['total']
    out['advantage']=gap
    out['relative']=gap/base['total']
    out['phase_price_per_rotor']=PRICE['phase']+gap/5.
    out['binary_credit_fraction']=gap/base['total']
    out['binary_support_credit_fraction']=gap/(base['read_support']+base['comparisons']+base['directional'])
    out['phase_error_fixed_center_deg']=brentq(lambda v:errors('C4',degrees=v)[1]-LIMIT,0,20)
    out['phase_error_thermal_deg']=angle_limit('C4',height('C4'))
    out['retention_lambda']=(TOTAL_B/barrier_min('C4')-6)/15
    out['retention_derate_B11']=1-barrier_min('B11')/height('B11')
    out['retention_derate_C4']=1-barrier_min('C4')/height('C4')
    def balance(lam=0.,angle=0.,eta=1.):
        a,b=price('B11',eta=eta),price('C4',lam=lam,eta=eta,angle=angle)
        assert a['qualifies'] and b['qualifies']
        return a['total']-b['total']
    for key,fun,lo,hi in [('angle_deg',lambda x:balance(angle=x),0.,18.),
                          ('lambda',lambda x:balance(lam=x),0.,out['retention_lambda']-.0001)]:
        out['bill_'+key]=brentq(fun,lo,hi) if fun(lo)*fun(hi)<0 else None
    # Sensitivity to within-well shape: a smooth harmonic admixture without
    # changing the barrier height. Compute for both, price not inferred.
    def shaped(a,c):
        from physics import read_error
        b=height(a)
        u,p=thermal(b,480)
        s=np.sin(np.pi*u)**2
        w=p*np.exp(-b*c*s*(1.-s)); w/=w.sum()
        m=math.sqrt(2*READ/11)
        end=float(w@ndtr(-m*(1-2*np.maximum(u,0))))
        if a=='B11': return -math.expm1(11*math.log1p(-end))
        z=2*np.pi*u/4
        v=ndtr(-m*(np.cos(z)-np.sin(z)))
        y=ndtr(-m*(np.cos(z)+np.sin(z)))
        e=float(w@(v+y-v*y))
        return -math.expm1(math.log1p(-end)+5*math.log1p(-e))
    out['sharp_binary_one_read']=brentq(lambda c:shaped('B11',c)-LIMIT,0,.98)
    for c in [0.,.25,.5,.75,.9]:
        for d in ['B11','C4']:out[d+'_shape_'+str(c)]=shaped(d,c)
    return out

def main():
    rows=[]
    for mode in ['fixed','integer','continuous']:
        for l in [0.,.25,.5,1.]:
            for d in DESIGNS:rows.append(price(d,lam=l,mode=mode))
    export(rows,'results/ledger.csv')
    out=change_points()
    Path('results/prices.json').write_text(json.dumps(PRICE,indent=2)+'\n')
    Path('results/crossover.json').write_text(json.dumps(out,indent=2)+'\n')
    for d in DESIGNS:
        r=price(d)
        print(d,r['qualifies'],r['exposure'],r['total'],r['fJ'])
    print(out)
if __name__=='__main__':main()
