"""Fairer challenger: two opposite pins on a circle, or two on an open arc.
The latter has only one connecting pass and needs a signed drive. The closed
circle needs two passes but only one drive direction. A fixed detector reads
the projection, so displacement near a pole enters to second order.
"""
import csv,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.special import ndtr
from scipy.optimize import brentq
from channel import READ,LIMIT,KT
from geometry import export,axes
from physics import thermal,read_error,pitch2,motion_profile,BASE_WORK,TOTAL_B
from capture import loss,bracket
from challenges import first_pass
from billing import LOGIC,PRICE
from strict import M,BETA
from passage import system,union,EPS,TAU
PULSE=math.pi/2.
NAMES=('B11','C4','Arc11','Ring11')
with open('results/ring_logic.csv') as f:
    logic={**LOGIC,'Ring11':{k:float(v) for k,v in next(csv.DictReader(f)).items() if k!='design'}}
def geometry(name):
    if name=='B11':return 11,11,0
    if name=='C4':return 6,21,5
    return 11,22 if name=='Ring11' else 11,11

def beta_for(name,lam):
    m,L,_=geometry(name)
    return min(BETA,TOTAL_B/(m+lam*(L-m)))

@lru_cache(None)
def error(name,b,noise,bias=0.):
    if name in ('B11','C4'):return read_error(name,b,noise,bias,224)[1]
    u,p=thermal(b,224)
    loss=float(p@ndtr(-M*np.cos(math.pi*u+math.radians(bias))/noise))
    return -math.expm1(11*math.log1p(-loss))
@lru_cache(None)
def cutoff(name,b,angle=0.):
    f=lambda noise:error(name,b,noise,angle)-LIMIT
    if f(.01)>0:return 0.
    return brentq(f,.01,2.)
def spacing_sq(name):
    assert name in NAMES
    if name in ('Ring11','Arc11'):return np.full(11,PULSE**2)
    return np.array([pitch2(name,a) for a in axes(name)])

@lru_cache(None)
def storage(name,b):
    from passage import bracket as bound
    s=spacing_sq(name)
    if name in ('Ring11','Arc11'):
        n=2 if name=='Ring11' else 1
        bounds=bound(s,np.full(11,b),np.full(11,n))
        return tuple(union(x) for x in bounds)
    return tuple(system(name,s,np.full(len(s),b)))

@lru_cache(None)
def motion(name,b,lam):
    s=spacing_sq(name)
    if name in ('Ring11','Arc11'):
        steps=[(1151/1152,PULSE**2,name=='Ring11',2 if name=='Ring11' else 1)]
    else:
        steps=[(f,pitch2(name,a),inner,4 if a=='C4' else 1)
               for (a,inner),f in motion_profile(name).items()]
    assert abs(sum(v[0] for v in steps)-1151/1152)<1e-12
    W=lambda x:BASE_WORK*x/PULSE
    # The reflected outer ends are treated like the line reference. The
    # conservatively counted backward excursion and late capture are extra.
    risk=max(loss(b,W(x),inner)+first_pass(b,W(x),inner,0.)+EPS for _,x,inner,_ in steps)
    drive=sum(f*(PRICE['drive']+(W(x)+2*b*(1+lam*(n-1)))/PRICE['efficiency']) for f,x,_,n in steps)
    wait=80*max(s)*TAU*bracket(b)[1]*1e9
    return float(drive),risk,wait

def bill(name,eta=1.,lam=1/3,angle=0.,adaptive=False,phase_price=1000.):
    m,L,h=geometry(name)
    b=beta_for(name,lam)
    s=spacing_sq(name)
    mn0,mn1,sd0,sd1=storage(name,b)
    drive,act,window=motion(name,b,lam)
    threshold=cutoff(name,b,angle)
    r=(eta/threshold)**2 if adaptive and threshold and sd1<=LIMIT else 1.
    read=error(name,b,eta/math.sqrt(r),angle)
    feasible=bool(max(sd1,read,act)<=LIMIT*(1+1e-6))
    row=logic['B11' if name=='Arc11' else name]
    acquire=2*(READ+11*PRICE['sample'])*r+22*PRICE['threshold']
    ctrl=row['packed']*PRICE['fabric']+row['avg_loaded']*PRICE['net']
    dirs=row['actuators']*(PRICE['direction']+PRICE['latch'])
    refs=h*phase_price
    other=L*PRICE['edge_reserve']+PRICE['common']
    total=acquire+ctrl+dirs+refs+other+drive
    return dict(design=name,lam=lam,eta=eta,angle=angle,adaptive=adaptive,beta=b,
        pin_total=b*(m+lam*(L-m)),mean_pitch2=float(np.mean(s)),
        force_ratio=max(np.sqrt(s))/PULSE,peak_work=BASE_WORK*max(s)/PULSE,
        read=read,eta_limit=threshold,exposure=r,minimum_lo=mn0,minimum_hi=mn1,
        saddle_lo=sd0,saddle_hi=sd1,pulse=act,wait_bound_ns=window,ok=feasible,
        acquisition=acquire,drives=dirs,logic=ctrl,references=refs,support=other,push=drive,
        nominal=total,total=total if feasible else '')
def main():
    rows=[bill(d,eta,l,angle,mode) for l in [0.,1/3,1.] for eta in (.8,1.)
          for angle in [0.,1.,2.,4.] for mode in [False,True] for d in NAMES]
    export(rows,'results/duel.csv')
    curves=[]
    for d in NAMES:
        t=brentq(lambda b:storage(d,b)[3]-LIMIT,20.,60.)
        lo=brentq(lambda b:storage(d,b)[2]-LIMIT,20.,60.)
        m,L,_=geometry(d)
        lam=lambda b:(TOTAL_B/b-m)/(L-m) if L>m else None
        a=brentq(lambda b:error(d,50.,1.,b)-LIMIT,0.,30.) if d!='B11' else None
        curves.append(dict(design=d,barrier_sufficient=t,barrier_necessary=lo,
                lam_sufficient=lam(t),lam_necessary=lam(lo),
                angle_limit_50=a,eta_limit_50=cutoff(d,50.),read_50=error(d,50.,1.)))
    export(curves,'results/duel_limits.csv')
    cross=[]
    for lam in [0.,1/3,1.]:
        for adaptive in [False,True]:
            for eta in [.8,1.]:
                src={name:bill(name,eta,lam,adaptive=adaptive) for name in NAMES}
                ok={k:v['total'] for k,v in src.items() if v['ok']}
                winner=min(ok,key=ok.get)
                runner=sorted(ok,key=ok.get)[1] if len(ok)>1 else None
                gap=ok[runner]-ok[winner] if runner else None
                print('lambda %.3g adaptive='%lam,adaptive,'eta',eta,winner,ok)
                cut=None
                if 'C4' in ok and 'Ring11' in ok:
                    cut=1000.+(ok['C4']-ok['Ring11'])/6.
                    assert abs(bill('C4',eta,lam,adaptive=adaptive,phase_price=cut)['total']-
                         bill('Ring11',eta,lam,adaptive=adaptive,phase_price=cut)['total'])<1e-6
                cross.append(dict(lam=lam,adaptive=adaptive,eta=eta,winner=winner,runner=runner,
                    gap=gap,relative=gap/ok[runner] if gap is not None else '',gap_J=gap*KT if gap is not None else '',
                    phase_cost_parity_ring_c4=cut))
    export(cross,'results/duel_cross.csv')
    print(Path('results/duel_limits.csv').read_text())
if __name__=='__main__':main()
