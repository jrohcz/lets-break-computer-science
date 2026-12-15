"""Common pulse, common material and a full bill for four constructive bounds.
Proved one-sided inequalities are carried as Fractions until the final CSV.
Floating point Gaussian integration and mean-exit expressions are checks only.
"""
import math
from fractions import Fraction as F
import numpy as np
from scipy.optimize import brentq
from geometry import axes,export,q
from substance import layout,upper,PI0,round_up,L
from settle import probe,N,EPS,ETA,SPAN
from billing import LOGIC,PRICE
from channel import READ,LIMIT,barriers,sample,KT,profiles
from physics import motion_profile,axis_error
from capture import loss,bracket
from passage import system,union,TAU
from challenges import first_pass

# Two additional witnesses budget the sum of all four failure probabilities.
CAP={'B11':'1','C4':'1','Mix':'1.00413','P3':'1.25109'}
ROBUST={'Mix':'1.007','P3':'1.3'}

def candidate(d,k):
    return [(t,n,x,b*k/F(CAP[d])) for t,n,x,b in layout(d)]

def schedule(d,g):
    assert [t for t,n,x,b in g for _ in range(n)]==axes(d)
    m=float(2*READ/11)**.5
    def meter(eta,order=160,bias=0.):
        p=[]
        for t,n,x,b in g:
            margin=math.sqrt(float(x))*m/eta
            if t[0]=='C':
                z=math.pi/q(t)
                margin*=math.sin(z)/z
            p.extend([axis_error(t,margin,float(b),bias,order)]*n)
        return max(union([err[s-1] for err,s in zip(p,side)]) for side,_ in profiles(d))
    return meter

def bill(d,k):
    g=candidate(d,k)
    exposure=slope=force=pin=read=pulse=F()
    op=dwell=approx=0.
    log=LOGIC[d]
    for t,n,x,b in g:
        w=F((q(t)-1)**2) if t[0]=='P' else (q(t)/PI0)**2
        exposure+=n*w*x
        slope=max(slope,(b/50)**2/x)
        force=max(force,x/SPAN**2)
        assert b<=50*k*x and b<=50
        weighted=b*(1+F(barriers(t)-1,3))
        pin+=n*weighted
        work=800*x/SPAN
        op+=sum(f for (a,_),f in motion_profile(d).items() if a==t)*(
            PRICE['drive']+float(work+2*weighted)/PRICE['efficiency'])
        r,c,e=probe(t,x,b,N)
        read+=n*r
        pulse=max(pulse,c+e+EPS)
        dwell=max(dwell,80*TAU*1e9*float(x)*bracket(float(b))[1])
        # Double Gaussian quadrature, two loss sides even for an end stop.
        v=loss(float(b),float(work),True,order=200)
        z=first_pass(float(b),float(work),True,0.)
        assert v<float(c) and z<float(e)
        approx=max(approx,v+z+float(EPS))
    assert slope<=k*k and force<=1 and pin<=550 and exposure<=11
    hold=upper(g)
    summed=2*read+hold+pulse
    assert max(read,hold,pulse)<L
    assert (summed<L)==(d not in ROBUST or k!=F(CAP[d]))
    values=np.array([(float(x),float(b)) for _,n,x,b in g for _ in range(n)])
    hl,hh=system(d,values[:,0],values[:,1])[2:]
    assert hl<=hh<=float(hold)*(1+1e-14)
    meter=schedule(d,g)
    eta=float(ETA)
    cutoff=brentq(lambda v:meter(v)-LIMIT,.25,1.3,xtol=1.e-14)
    angle=None
    if any(t[0]=='C' for t,n,x,b in g):
        angle=brentq(lambda b:meter(eta,bias=b)-LIMIT,0.,20.)
    assert meter(eta)<float(read) and abs(meter(cutoff,order=480)/LIMIT-1)<1e-9
    ledger=dict(signal=2*READ,sampling=2*sum(map(sample,axes(d)))*PRICE['sample'],
        thresholds=2*log['sensors']*PRICE['threshold'],
        control=log['packed']*PRICE['fabric']+log['avg_loaded']*PRICE['net'],
        directions=log['actuators']*(PRICE['direction']+PRICE['latch']),
        references=PRICE['phase']*sum(a[0]=='C' for a in axes(d)),
        support=PRICE['edge_reserve']*sum(map(barriers,axes(d)))+PRICE['common'],
        motion=op)
    total=sum(ledger.values())
    return dict(design=d,protocol='first' if k==F(CAP[d]) else 'tighter',
        kappa=float(k),eta=eta,pulse_ns=float(SPAN),elements=len(axes(d)),
        force_ratio=math.sqrt(float(force)),slope_ratio=math.sqrt(float(slope)),
        pin_kBT=float(pin),squared_radius_budget=float(exposure),
        hold_upper=round_up(hold),read_upper=round_up(read),motion_upper=round_up(pulse),
        union_upper=round_up(summed),whole_pass=bool(summed<L),
        hold_numeric=hh,read_numeric=meter(eta),motion_numeric=approx,
        eta_cutoff=cutoff,angle_cutoff_deg=angle,settle_ns_40=dwell,
        **ledger,total=total,joules=total*KT)

def main():
    out=[bill(d,F(k)) for table in (CAP,ROBUST) for d,k in table.items()]
    for r in out:
        r['saved_against_B11']=1-r['total']/out[0]['total']
        r['extra_J_vs_B11']=(out[0]['total']-r['total'])*KT
        print(r['design'],r['kappa'],r['eta_cutoff'],r['union_upper'],r['total'],r['saved_against_B11'])
    export(out,'results/transition.csv')
if __name__=='__main__':main()
